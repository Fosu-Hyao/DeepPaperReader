# 翻译引擎与排版保持

[返回实现计划导航](../../实现计划.md)

### 5.4 翻译引擎

P0 推荐：

```text
内置 PDFMathTranslate / pdf2zh engine bundle
```

本机已验证基线：

```text
D:\Users\hengyao.lian\tools\PDFMathTranslate\run-pdf2zh-academic-deepseek.cmd
```

当前已验证配置：

```text
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-flash
PDF2ZH_CONTEXT_CHARS=800
service=deepseek
```

已验证输出规则：

```text
source.pdf
source-dual.pdf
source-mono.pdf
```

已确认决策：

```text
P0 做内置翻译引擎。
```

这里的“内置”不是把 PDFMathTranslate 源码直接揉进主应用进程，而是随应用分发一个受版本管理的 engine bundle。主应用通过 `TranslationEngine` 接口调用这个 bundle 里的 `pdf2zh.exe` / CLI，并把它当成独立子进程管理。

内置 engine bundle 需要包含：

```text
engine/
  pdf2zh/
    manifest.json
    pdf2zh.exe
    runtime/
    site-packages/
    offline_assets_*.zip
    prompts/
      academic-cs-prompt.txt
    licenses/
```

当前本机参考包：

```text
D:\Users\hengyao.lian\tools\PDFMathTranslate\pdf2zh\build\pdf2zh.exe
D:\Users\hengyao.lian\tools\PDFMathTranslate\pdf2zh\build\runtime
D:\Users\hengyao.lian\tools\PDFMathTranslate\pdf2zh\build\site-packages
D:\Users\hengyao.lian\tools\PDFMathTranslate\pdf2zh\build\offline_assets_b2d2d00982467f3c5e01af1084a7e83d4ff16fff93704ad1300b6c0a892a8eb5.zip
```

本机检查到的重要事实：

```text
pdf2zh 版本：1.9.11
pdf2zh License-Expression：AGPL-3.0
BabelDOC 版本：0.2.33
BabelDOC License-Expression：AGPL-3.0
当前 PDFMathTranslate 便携目录体积：约 1.6 GB
```

所以 P0 必须把许可证、体积、升级和用户首次下载体验列为核心工程问题，而不是后续再补。

应用调用方式：

```text
应用定位内置 engine bundle
-> 读取 engine manifest
-> 校验 pdf2zh.exe、runtime、site-packages、offline assets 是否存在
-> 应用传入输入 PDF、输出目录、线程数、prompt、模型配置
-> 后端以 subprocess 调用内置 pdf2zh.exe
-> 应用读取 stdout/stderr 解析进度
-> 应用检查 dual/mono 输出是否存在且可打开
```


## 10. 翻译引擎设计

### 10.1 接口

```python
class TranslationEngine:
    def validate(self) -> EngineStatus: ...
    def create_job(self, request: TranslationRequest) -> TranslationJob: ...
    def run(self, job_id: str) -> TranslationResult: ...
    def cancel(self, job_id: str) -> None: ...
```

`TranslationRequest`：

```python
{
  "paper_id": str,
  "source_pdf_path": str,
  "output_dir": str,
  "lang_from": "en",
  "lang_to": "zh",
  "pages": None | "1-3,5",
  "thread_count": int,
  "provider": str,
  "model": str,
  "context_chars": int,
  "prompt_path": str | None,
  "ignore_cache": bool
}
```

`TranslationResult`：

```python
{
  "mono_pdf_path": str,
  "dual_pdf_path": str,
  "log_path": str,
  "elapsed_seconds": float
}
```

### 10.2 P0 调用策略

P0 主线：

```text
调用应用内置 engine bundle 里的 pdf2zh.exe。
```

开发期可以临时复用本机已有脚本做验证，但产品代码不能依赖交互式 `.cmd` 作为主路径。原因是 `.cmd` 会询问 reference start page 和 thread count，不适合稳定的后台任务 API。

正式封装必须绕开交互脚本，直接调用 CLI：

```text
pdf2zh.exe <source.pdf> -s deepseek -t 2 -o <output_dir>
```

如果需要自定义 prompt：

```text
pdf2zh.exe <source.pdf> -s deepseek -t 2 --prompt <prompt.txt> -o <output_dir>
```

内置 engine bundle 的 manifest：

```json
{
  "engine": "pdfmathtranslate",
  "pdf2zh_version": "1.9.11",
  "babeldoc_version": "0.2.33",
  "license": "AGPL-3.0",
  "platform": "windows-x64",
  "entry": "pdf2zh.exe",
  "runtime_dir": "runtime",
  "site_packages_dir": "site-packages",
  "offline_assets": "offline_assets_b2d2d00982467f3c5e01af1084a7e83d4ff16fff93704ad1300b6c0a892a8eb5.zip",
  "default_prompt": "prompts/academic-cs-prompt.txt",
  "known_output_suffixes": ["-mono.pdf", "-dual.pdf"]
}
```

启动时必须验证：

- manifest 存在且字段完整。
- `pdf2zh.exe` 存在。
- `runtime/` 存在。
- `site-packages/pdf2zh-*.dist-info/METADATA` 存在。
- `offline_assets_*.zip` 存在。
- `pdf2zh.exe --help` 能在超时时间内返回。
- `pdf2zh` 版本与 manifest 一致或给出明确警告。

开发期本机参考脚本仍保留为人工验证入口：

```text
D:\Users\hengyao.lian\tools\PDFMathTranslate\run-pdf2zh-academic-deepseek.cmd
```

但应用后端不应把它作为 P0 主入口。

### 10.3 缓存键

缓存策略已确认不做过严的“所有参数完全一致才命中”。P0 采用两级策略：

```text
核心命中：可以直接复用
参数提示：可以复用，但 UI 提示参数不同，用户可选择强制重译
```

核心命中字段：

```text
paper_sha256
engine_name
engine_major_version
lang_from
lang_to
pages
output_type
```

参数提示字段：

```text
provider
model
context_chars
prompt_hash
glossary_hash
pdf2zh_config_hash
```

不进入缓存命中的字段：

```text
thread_count
created_at
temporary_output_dir
ignore_cache
```

规则：

- 核心命中字段一致时，默认复用最新成功翻译结果。
- 参数提示字段不一致时，UI 显示“已有译文由不同模型 / prompt / 术语表生成”，提供“直接打开已有译文”和“重新翻译”。
- 页码范围、目标语言、输出类型不同，必须新建 translation 记录。
- 用户勾选 `ignore_cache` 时强制新建翻译任务。
- 缓存复用不能覆盖旧文件；新翻译始终写入新的 `translation_id` 目录。

### 10.4 失败处理

必须 fail fast 的情况：

- PDF 文件不存在。
- PDF 无法打开。
- 翻译引擎路径不存在。
- API key 未配置。
- provider 不支持。
- 进程返回非 0。
- 进程返回 0 但 `mono.pdf` 或 `dual.pdf` 缺失。
- 输出 PDF 无法被 PDF.js 或 pypdf 打开。

不允许：

- 翻译失败后用空 PDF 冒充成功。
- 只生成日志但标记成功。
- 模型失败后静默换另一个模型。
- 找不到 PDFMathTranslate 时悄悄降级成纯文本翻译。

如果要降级，必须在 UI 和任务状态里明确显示 `fallback_reason`。


## 23. 当前本机已知基线

这些是本机已经验证过、开发时可直接复用的事实：

- PDFMathTranslate 启动脚本：
  `D:\Users\hengyao.lian\tools\PDFMathTranslate\run-pdf2zh-academic-deepseek.cmd`
- 当前默认模型：
  `deepseek-v4-flash`
- 当前默认 API：
  `https://api.deepseek.com`
- 当前默认上下文：
  `PDF2ZH_CONTEXT_CHARS=800`
- 输出命名：
  `xxx-dual.pdf` 和 `xxx-mono.pdf`
- 已知脚本交互问题：
  自动化重定向 stdin 时，空行不能可靠表示“全文翻译”；若要翻译全文，可把 reference start page 设置为 PDF 总页数 + 1。
- PyMuPDF 已确认为 P0 文本抽取依赖，开发环境和打包环境都需要安装 / 打包 PyMuPDF。
- 命令行视觉渲染测试若不安装 Poppler，可先用 PDF.js / Playwright 做前端截图验证。


