# 总体架构与工程结构

[返回实现计划导航](../../实现计划.md)

### 5.1 桌面应用

推荐：

```text
Tauri 2 + React + TypeScript + Vite
```

理由：

- Tauri 使用系统 WebView，应用体积和内存压力通常比 Electron 小。
- React 生态适合做复杂阅读 UI。
- TypeScript 能减少长期维护踩坑。
- Tauri 的 Rust 层适合做文件系统、进程管理、窗口控制和系统集成。

Tauri 负责：

- 启动桌面窗口。
- 管理本地文件选择器。
- 启动 / 停止 Python sidecar 服务。
- 管理应用数据目录。
- 提供必要的本机 API 给前端。

React 负责：

- 阅读界面。
- PDF viewer。
- 翻译任务状态。
- AI 对话侧栏。
- 设置页。
- 论文库列表。


### 5.3 本地后端

推荐：

```text
FastAPI + Python
```

用途：

- 管理论文库。
- 管理翻译任务。
- 封装 PDFMathTranslate。
- 提供 AI 问答 API。
- 管理 SQLite 数据库。
- 管理缓存目录。

注意：

- FastAPI 的 `BackgroundTasks` 适合轻任务；翻译 PDF 这种长任务应使用独立 worker / subprocess / task runner。
- 后端 API 不应把 `UploadFile` 这类临时资源直接传给后台任务。应该先落盘，再把 paper_id / file_path 传给任务。
- 重任务要支持取消、超时、日志、状态持久化。


## 6. 总体架构

```text
Tauri Desktop
  |
  |-- React UI
  |     |-- PDF.js Viewer
  |     |-- Translation Panel
  |     |-- AI Chat Panel
  |     |-- Paper Library
  |     |-- Settings
  |
  |-- Tauri Rust Layer
  |     |-- file picker
  |     |-- app data dir
  |     |-- start/stop FastAPI sidecar
  |     |-- process lifecycle
  |
  |-- Local FastAPI Sidecar
        |-- papers API
        |-- translation jobs API
        |-- qa API
        |-- settings API
        |-- SQLite
        |-- PDFMathTranslate wrapper
        |-- LLM provider wrapper
        |-- cache manager
```

数据流：

```text
用户导入 PDF
-> Tauri 打开文件选择器并把用户显式选择的本地路径传给前端
-> React 调用 FastAPI `/papers/import`
-> FastAPI 校验 PDF、计算 sha256、复制文件到应用数据目录、创建或复用 paper 记录
-> React 打开 source.pdf
-> 用户点击翻译
-> FastAPI 创建 translation_job
-> TaskRunner 调用 PDFMathTranslate
-> 输出 dual.pdf / mono.pdf / log.txt
-> React 轮询 job 状态
-> 成功后 PDF.js 打开 translated PDF
-> 用户提问，可选划段落或划句作为约束
-> React 发送 question + optional selection + page 信息
-> FastAPI ContextBuilder 组装上下文
-> LLMProvider 调用模型
-> 返回 answer + citations
-> React 在侧栏展示答案，并支持跳转页码
```

## 7. 应用目录与文件布局

### 7.1 仓库结构

建议仓库结构：

```text
paper-reader/
  apps/
    desktop/
      src/
      src-tauri/
      package.json
      vite.config.ts
    api/
      app/
        main.py
        api/
        core/
        services/
        workers/
        db/
        schemas/
      pyproject.toml
  packages/
    pdf-viewer/
    ui/
    shared-types/
  docs/
    architecture.md
    development.md
    translation-engine.md
    qa-engine.md
  tests/
    fixtures/
      small-paper.pdf
      two-column-paper.pdf
```

### 7.2 用户数据目录

Windows 下建议放在 Tauri app data dir，对应类似：

```text
%APPDATA%\DeepPaperReader\
```

内部结构：

```text
DeepPaperReader/
  config/
    settings.json
    api-providers.local.json
  db/
    app.sqlite
  library/
    papers/
      <paper_id>/
        source.pdf
        metadata.json
        text.json
        thumbnails/
        translations/
          <translation_id>/
            mono.pdf
            dual.pdf
            log.txt
            manifest.json
  cache/
    pdfjs/
    text_index/
    fts/
    temp/
  logs/
    app.log
    api.log
```

### 7.3 文件命名原则

- 导入后内部文件统一命名为 `source.pdf`。
- 不依赖用户原始文件名作为主键。
- 主键使用 `paper_id`。
- 原始文件名保存在数据库字段 `original_filename`。
- 原始路径保存在数据库字段 `original_path`，仅用于展示和“打开所在文件夹”。
- 翻译结果放到对应 `translation_id` 目录。
- 不覆盖历史翻译结果；缓存命中和复用由翻译缓存策略控制。

### 7.4 PDF 导入责任边界

P0 已确认：

- Tauri 只负责文件选择器和本机窗口交互。
- React 拿到用户显式选择的 `source_path` 后调用 FastAPI `/papers/import`。
- FastAPI 负责文件存在性检查、PDF header 检查、sha256、复制到 library、创建或复用 `papers` 记录。
- 这样文件落盘和数据库写入在同一层完成，避免 Tauri 复制成功但后端建库失败造成孤儿文件。
- FastAPI 只接受用户通过文件选择器传入的明确路径，不提供任意目录扫描。


## 14. 开源复用清单

本项目的默认实现策略是：**成熟基础设施尽量复用，业务胶水和产品体验自己写**。

不要自己手写这些东西：

- PDF 渲染器。
- PDF 翻译排版回填引擎。
- 基础 UI primitive。
- HTTP API 框架。
- SQLite ORM / migration。
- 测试浏览器驱动。
- LLM SDK 的底层 HTTP 兼容细节。

需要自己写的部分：

- 论文阅读产品体验。
- 原文 / 译文双栏同步。
- 翻译任务状态机。
- PDFMathTranslate / BabelDOC 的工程封装。
- 本地缓存、去重和任务日志。
- 整篇论文 FTS5 检索、选区约束和页码引用的 AI 上下文组装。
- AI 回答引用和页码跳转。
- 配置向导、错误提示和隐私边界。

### 14.1 P0 锁定复用模块

| 模块 | 复用库 / GitHub 仓库 | 用途 | 我们自己写什么 | 阶段 |
| --- | --- | --- | --- | --- |
| 桌面壳 | `tauri-apps/tauri` | 低内存桌面应用、系统 WebView、窗口管理、文件选择、本机进程控制 | 启动 / 停止 FastAPI sidecar、应用数据目录、窗口生命周期、错误边界 | P0 |
| Tauri 插件 | `tauri-apps/plugins-workspace` | dialog、fs、shell、store、opener 等本机能力 | 最小权限配置、路径白名单、进程生命周期封装 | P0 |
| 前端框架 | `facebook/react`、`vitejs/vite`、`microsoft/TypeScript` | 阅读器 UI 和状态驱动界面 | 论文阅读页面、任务流、AI 侧栏、双栏模式 | P0 |
| Server state | `TanStack/query` | 后端 API 状态、轮询、缓存、失败重试控制 | 翻译任务轮询策略、错误消息映射、缓存失效规则 | P0 |
| Client state | `pmndrs/zustand` | 当前阅读状态、面板状态、临时 UI 状态 | page / zoom / variant / selected text / panel layout 状态模型 | P0 |
| UI primitive | `radix-ui/primitives` | Dialog、Popover、Tooltip、Menu、Tabs 等无障碍基础组件 | 论文阅读工具栏、任务配置弹窗、右侧 AI 面板交互 | P0 |
| UI 组件样式 | `shadcn-ui/ui` | 可复制、可审查的 React 组件基线 | 统一设计系统、阅读器专用组件、深浅主题 | P0 |
| 图标 | `lucide-icons/lucide` | 工具按钮图标 | tooltip 文案、快捷操作布局 | P0 |
| CSS | `tailwindlabs/tailwindcss` | 快速构建设计系统和响应式布局 | 阅读器密度、主题 token、PDF 区域布局约束 | P0 |
| 分栏布局 | `bvaughn/react-resizable-panels` | 左侧栏 / PDF / AI 面板拖拽分栏 | 面板宽度持久化、窄屏布局策略 | P0 |
| 虚拟滚动 | `TanStack/virtual` | 大 PDF 页面懒渲染、降低内存 | PDF page window、canvas 回收、滚动同步 | P0 |
| PDF 渲染 | `mozilla/pdf.js` / `pdfjs-dist` | PDF canvas 渲染、text layer、搜索、选区基础能力 | 原文 / 译文双栏同步、选区坐标、阅读模式 | P0 |
| PDF 文本抽取 | `pymupdf/PyMuPDF` | 论文文本抽取、页内 block / 段落切分、words / bbox 坐标 | PyMuPDFParser、paper_chunks 生成、扫描版检测、页码引用 | P0 |
| PDF 基础检查 | `py-pdf/pypdf` | 页数读取、PDF 可打开性校验、轻量测试断言 | 导入校验、翻译结果校验、测试断言 | P0 |
| 本地 API | `fastapi/fastapi`、`encode/uvicorn`、`pydantic/pydantic` | HTTP API、schema 校验、本地服务 | papers / translations / qa / settings API | P0 |
| 数据库 ORM | `fastapi/sqlmodel` 或 `sqlalchemy/sqlalchemy` | SQLite ORM、类型化模型 | 数据模型、repository、事务边界 | P0 |
| Migration | `sqlalchemy/alembic` | SQLite schema 迁移 | migration 版本管理、升级检查 | P0 |
| 翻译排版 | `PDFMathTranslate/PDFMathTranslate` | 高保真 PDF 翻译和版式回填 | TranslationEngine 封装、任务队列、缓存键、日志解析 | P0 |
| 翻译底座评估 | `PDFMathTranslate/PDFMathTranslate-next`、`funstory-ai/BabelDOC` | 后续评估更强 layout-preserving 翻译能力 | 作为可替换引擎，不阻塞 P0 | P1 |
| LLM SDK | `openai/openai-python`、`encode/httpx` | DeepSeek / OpenAI-compatible 调用 | LLMProvider 抽象、prompt、引用 JSON 约束、错误映射 | P0 |
| 后端测试 | `pytest-dev/pytest` | Python 单元和集成测试 | import / translation job / qa API 测试 | P0 |
| 前端测试 | `vitest-dev/vitest`、`testing-library/react-testing-library` | React 组件测试 | 工具栏、任务面板、AI 面板行为测试 | P0 |
| 端到端测试 | `microsoft/playwright` | 真浏览器 UI 流程和截图回归 | PDF 打开、翻译结果展示、双栏同步、视觉检查 | P0 |

### 14.2 P1/P2 可选复用模块

| 模块 | 复用库 / GitHub 仓库 | 用途 | 引入条件 |
| --- | --- | --- | --- |
| 结构化论文解析 | `grobidOrg/grobid` | 标题、作者、摘要、章节、参考文献、citation graph | 要做当前章节问答、引用关系、综述功能时 |
| 表格抽取 | `jsvine/pdfplumber` | 表格和版面文本抽取 | 需要实验表格解释和结果对比时 |
| OCR | `ocrmypdf/OCRmyPDF`、`tesseract-ocr/tesseract` | 扫描版 PDF OCR | 支持扫描版论文时 |
| 中文 / 复杂 OCR | `PaddlePaddle/PaddleOCR` | 图表文字、复杂版面 OCR | 扫描版和图表问答质量要求提高时 |
| 本地模型 | `ollama/ollama-python` | Ollama 本地模型问答 | 用户希望尽量不出网时 |
| 多 provider 路由 | `BerriAI/litellm` | 统一 OpenAI、Anthropic、Gemini、Ollama 等 provider | provider 数量多到维护 SDK 成本过高时 |
| 全文搜索 | SQLite FTS5 | P0 整篇论文问答 chunk 检索；P1 扩展到标题、文件名、笔记、抽取文本搜索 | P0 |
| 本地向量检索 | `asg017/sqlite-vec` | 轻量 embedding 检索 | 仍坚持 SQLite 单文件架构时 |
| 更强向量库 | `lancedb/lancedb` | 多论文语义搜索、多模态检索 | 语义搜索数据量和功能超过 sqlite-vec 时 |
| 插件系统 | `pluggy` | 翻译引擎、解析器、导出器插件化 | P2 开放第三方扩展时 |
| 打包 Python sidecar | `pyinstaller/pyinstaller` | FastAPI sidecar 可执行文件 | 从开发版走向安装包时 |
| 日志 | `Delgan/loguru` 或 Python 标准 `logging` | 后端日志 | 若标准 logging 配置成本过高再引入 loguru |

### 14.3 暂不引入或谨慎引入

| 库 / 框架 | 暂不引入原因 | 何时重新考虑 |
| --- | --- | --- |
| Electron | 内存占用和包体通常高于 Tauri，不符合“占用内存不大”的核心目标 | 如果 Tauri + Python sidecar 打包体验长期不可接受 |
| LangChain | P0 采用自写 SQLite FTS5 ContextBuilder，更轻、更可控、更容易保证页码引用 | P2 做复杂 agent、多工具链、批量综述时 |
| LlamaIndex | P0 不做完整 RAG，避免引入大框架和隐式行为 | 多论文知识库和复杂索引稳定后 |
| Celery + Redis | 本地个人应用不应要求额外服务 | 翻译任务变成多进程并发队列且 SQLite 状态机不够用时 |
| Chroma / Qdrant | P0 不做向量检索，且本地部署复杂度高于 SQLite | P2 做大量论文语义库时 |
| 从零 PDF 编辑 / 回填库 | PDF 排版是最高风险点，不能自己硬写 | 只作为研究，不作为主线 |

### 14.4 复用边界和许可证检查

进入开发前必须逐个确认：

- 许可证是否允许本项目的开源发布方式。
- AGPL 依赖是否会影响整个应用分发方式。
- PDFMathTranslate / pdf2zh / BabelDOC 作为内置 engine bundle 分发时，对主应用许可证和分发说明的影响。
- 是否允许保留“使用外部 pdf2zh 路径”的高级选项，作为调试、升级或减小安装包体积的 fallback。
- 每个可选依赖是否能懒安装，避免 P0 安装包过大。

当前判断：

- P0 确认做内置翻译引擎，但应把 PDFMathTranslate 当作独立 engine bundle / 子进程调用，避免 UI 或 API 直接耦合其内部源码。
- 内置 bundle 必须带 manifest、license 文件、版本信息和启动自检。
- 项目整体已确认采用 AGPL-3.0 兼容开源路线；所有内置 AGPL 组件必须保留 license、版本和修改记录。
- 当前本机 PDFMathTranslate 便携目录约 1.6 GB，P0 需要设计首次安装 / 首次下载 / portable 包体积策略。
- P0 不内置 GROBID、PaddleOCR、向量库。
- P0 只锁定能直接支撑“导入 PDF -> 翻译 -> 双栏阅读 -> 整篇论文问答（选区作为约束）”的依赖。


