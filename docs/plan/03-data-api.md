# 数据模型与后端 API

[返回实现计划导航](../../实现计划.md)

### 5.5 数据存储

P0 推荐：

```text
SQLite
```

原因：

- 本地个人应用足够用。
- 无需额外服务。
- 容易备份和迁移。
- 适合存论文元数据、任务、问答记录、设置。

P1/P2 如果要做语义搜索，可以增加：

```text
sqlite-vec 或 LanceDB
```

推荐策略：

- P0 不引入向量库。
- P0 用 SQLite FTS5 + 页码 / 章节 chunk 支撑整篇论文问答检索。
- P1 扩展 SQLite FTS5 到标题、文件名、笔记、抽取文本全文搜索。
- P2 再引入 sqlite-vec 或 LanceDB 做多论文语义搜索。


## 8. 数据模型

P0 SQLite 表：

### 8.1 papers

```text
id                  TEXT PRIMARY KEY
sha256              TEXT NOT NULL
original_filename   TEXT NOT NULL
original_path       TEXT
title               TEXT
authors             TEXT
page_count          INTEGER
has_text_layer       INTEGER DEFAULT 1
unsupported_reason   TEXT
source_path         TEXT NOT NULL
created_at          TEXT NOT NULL
updated_at          TEXT NOT NULL
last_opened_at      TEXT
last_page           INTEGER DEFAULT 1
```

约束：

- `sha256` 用于去重。
- 同一 PDF 重复导入时，默认打开已有记录，而不是复制多份。
- 导入策略为复制 PDF 到应用数据目录，避免原文件移动影响阅读、翻译缓存和问答记录。
- `original_path` 不作为读取主路径，仅用于展示和打开原文件所在位置。

### 8.2 translation_jobs

```text
id                  TEXT PRIMARY KEY
paper_id            TEXT NOT NULL
status              TEXT NOT NULL
engine              TEXT NOT NULL
provider            TEXT NOT NULL
model               TEXT
lang_from           TEXT
lang_to             TEXT
pages               TEXT
thread_count        INTEGER
api_concurrency     INTEGER
context_chars       INTEGER
prompt_hash         TEXT
output_dir          TEXT NOT NULL
mono_pdf_path       TEXT
dual_pdf_path       TEXT
log_path            TEXT
error_message       TEXT
created_at          TEXT NOT NULL
started_at          TEXT
finished_at         TEXT
```

`status` 枚举：

```text
queued
running
succeeded
failed
cancelled
```

### 8.3 qa_sessions

```text
id                  TEXT PRIMARY KEY
paper_id            TEXT NOT NULL
title               TEXT
created_at          TEXT NOT NULL
updated_at          TEXT NOT NULL
```

### 8.4 qa_messages

```text
id                  TEXT PRIMARY KEY
session_id          TEXT NOT NULL
role                TEXT NOT NULL
content             TEXT NOT NULL
citations_json      TEXT
model               TEXT
created_at          TEXT NOT NULL
```

### 8.5 settings

```text
key                 TEXT PRIMARY KEY
value_json          TEXT NOT NULL
updated_at          TEXT NOT NULL
```

P0 中 API key 存本地配置文件，并通过设置页配置。必须满足：

- 不写入普通日志。
- 不提交 Git。
- UI 脱敏显示。
- 支持一键测试 provider 连接。
- P0 不接系统 keyring、不加密整个论文库；系统 keyring、库加密、隐私锁放 P1。

P0 已确认：翻译 API 和 AI 问答 API 分开配置、分开保存、分开测试连接、分开调用。两者可以默认填同一个 provider / base_url / model / API key，但数据结构不能强制共用。

配置文件建议：

```text
%APPDATA%\DeepPaperReader\config\api-providers.local.json
```

结构建议：

```json
{
  "translation_api": {
    "provider": "deepseek",
    "base_url": "https://api.deepseek.com",
    "model": "deepseek-v4-flash",
    "api_key": ""
  },
  "qa_api": {
    "provider": "deepseek",
    "base_url": "https://api.deepseek.com",
    "model": "deepseek-v4-flash",
    "api_key": ""
  }
}
```

SQLite `settings` 表只保存非敏感 UI 设置和引用，例如默认线程数、默认上下文长度、面板宽度、最近视图等；API key 不写入 SQLite 普通配置表。V0 设置页只保存配置并做脱敏展示，不发起真实外部模型调用；V1 再实现真实测试连接。

### 8.6 paper_chunks

P0 默认整篇论文问答需要轻量论文级上下文索引。已确认首版采用 SQLite FTS5 + 页码 / 章节 chunk，不引入 embedding、sqlite-vec 或 LanceDB。

```text
id                  TEXT PRIMARY KEY
paper_id            TEXT NOT NULL
page                INTEGER
chunk_index         INTEGER NOT NULL
text                TEXT NOT NULL
section_title       TEXT
char_count          INTEGER
token_estimate      INTEGER
source_variant      TEXT DEFAULT 'source'
created_at          TEXT NOT NULL
```

建议同时建立 FTS5 外部内容索引：

```sql
CREATE VIRTUAL TABLE paper_chunks_fts USING fts5(
  text,
  section_title,
  content='paper_chunks',
  content_rowid='rowid'
);
```

实现约束：

- `paper_chunks` 保留业务元数据，FTS5 表只负责检索。
- chunk 粒度优先按页内段落合并，目标约 800-1500 字符；不要跨页合并，避免引用页码不准确。
- 如果能识别章节标题，则写入 `section_title`；不能识别时允许为空。
- 每个 chunk 必须能回溯到 `paper_id + page + chunk_index`。
- 导入 PDF 或首次问答时异步建立索引，避免阻塞阅读。
- 后续加入 sqlite-vec / LanceDB 时复用 `paper_chunks`，不要推翻 chunk 表。

### 8.7 glossaries

P0 做轻量术语表，并支持全局术语表。论文级术语可以覆盖全局术语。

```text
id                  TEXT PRIMARY KEY
scope               TEXT NOT NULL
paper_id            TEXT
term                TEXT NOT NULL
translation         TEXT NOT NULL
note                TEXT
case_sensitive      INTEGER DEFAULT 0
created_at          TEXT NOT NULL
updated_at          TEXT NOT NULL
```

用途：

- 翻译 prompt 注入固定术语，减少模型名、数据集名、作者名乱翻。
- AI 问答解释术语时优先参考本地术语表。
- `scope='global'` 表示全局术语；`scope='paper'` 表示论文级术语。
- 同名术语冲突时，论文级术语优先于全局术语。
- 用户手动添加 / 编辑 / 删除；P0 不做复杂自动术语挖掘。

## 9. 后端 API 设计

### 9.1 基础

```text
GET /health
```

返回：

```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

### 9.2 论文

```text
POST /papers/import
GET  /papers
GET  /papers/{paper_id}
GET  /papers/{paper_id}/file/source
PATCH /papers/{paper_id}
DELETE /papers/{paper_id}
```

`POST /papers/import` 输入：

```json
{
  "source_path": "D:\\path\\paper.pdf"
}
```

行为：

- 该接口是 PDF 导入的唯一落盘入口。
- Tauri 只负责打开文件选择器，不直接复制 PDF 到 library。
- React 把用户显式选择的 `source_path` 传给 FastAPI。
- 检查文件存在。
- 检查扩展名和 PDF header。
- 计算 sha256。
- 复制到应用数据目录。
- 创建或复用 paper 记录。
- 尝试读取页数。
- 检测文本层。若扫描版 PDF 无可用文本层，P0 明确标记不支持翻译/AI 问答，并在打开时提示用户“扫描版 PDF 暂不支持，需要 OCR，当前版本未内置 OCR”。

`DELETE /papers/{paper_id}` 行为：

- UI 必须二次确认。
- 删除应用数据目录中的该论文 `source.pdf`。
- 删除该论文的翻译结果、translation jobs、chunks / FTS 索引、问答记录、阅读进度、论文级术语。
- 不删除全局术语表。
- 不删除用户原始路径中的 PDF；`original_path` 只用于展示和打开所在文件夹。

### 9.3 翻译任务

翻译 API 使用独立的 `translation_api` 配置，不读取 `qa_api`。

```text
POST /papers/{paper_id}/translations
GET  /translation-jobs/{job_id}
GET  /translation-jobs/{job_id}/log
POST /translation-jobs/{job_id}/cancel
GET  /papers/{paper_id}/translations
GET  /translations/{translation_id}/file/mono
GET  /translations/{translation_id}/file/dual
```

创建翻译任务输入：

```json
{
  "engine": "pdfmathtranslate",
  "provider": "deepseek",
  "model": "deepseek-v4-flash",
  "lang_from": "en",
  "lang_to": "zh",
  "pages": null,
  "thread_count": 2,
  "api_concurrency": 2,
  "context_chars": 800,
  "ignore_cache": false
}
```

V0 行为：

- 使用 `MockTranslationEngine`。
- 不调用 pdf2zh。
- 不读取真实 API key。
- 只验证任务创建、状态流转、取消、失败展示、持久化和 UI 轮询。

V1 行为：

- 使用内置 PDFMathTranslate / pdf2zh engine bundle。
- 从 `translation_api` 读取 provider / base_url / model / API key。
- 生成 `mono.pdf` / `dual.pdf`。

任务状态输出：

```json
{
  "id": "job_...",
  "paper_id": "paper_...",
  "status": "running",
  "progress": {
    "current": 8,
    "total": 39,
    "message": "Translating page 8/39"
  },
  "outputs": {
    "mono_pdf_url": null,
    "dual_pdf_url": null
  },
  "error_message": null
}
```

### 9.4 AI 问答

AI 问答 API 使用独立的 `qa_api` 配置，不读取 `translation_api`。

```text
POST /qa/sessions
POST /qa/ask
GET  /qa/sessions/{session_id}/messages
```

`POST /qa/ask` 输入：

```json
{
  "paper_id": "paper_...",
  "session_id": "session_...",
  "question": "这段方法的核心贡献是什么？",
  "scope": "selection",
  "selection": {
    "pdf_variant": "source",
    "page": 3,
    "text": "The proposed method ...",
    "rects": [
      {"x": 120, "y": 300, "width": 420, "height": 60}
    ]
  }
}
```

回答输出：

```json
{
  "answer": "这段主要说明...",
  "citations": [
    {
      "paper_id": "paper_...",
      "pdf_variant": "source",
      "page": 3,
      "quote": "The proposed method ...",
      "rects": [
        {"x": 120, "y": 300, "width": 420, "height": 60}
      ]
    }
  ]
}
```

P0 必须要求回答带 citations。没有足够上下文时，应该明确返回“当前选区不足以回答”，不要编造。

V0 行为：

- 使用 `MockLLMProvider`。
- 不调用真实 LLM。
- 不读取真实 API key。
- 保存 `qa_sessions` / `qa_messages`。
- 返回固定结构的 mock answer + citations，用于验证 UI、持久化和引用跳页。

V1 行为：

- 从 `qa_api` 读取 provider / base_url / model / API key。
- 使用 PyMuPDF + SQLite FTS5 构建整篇论文上下文。
- 真实调用 DeepSeek / OpenAI-compatible provider。


