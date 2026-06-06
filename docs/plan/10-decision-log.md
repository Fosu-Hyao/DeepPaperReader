# 决策日志与参考资料

[返回实现计划导航](../../实现计划.md)

## 24. 待确认问题



本节用于继续用苏格拉底式追问收口。每个问题都应该影响真实实现路线；如果答案不影响设计，就不列入这里。



### 24.1 首版是“依赖用户已有 PDFMathTranslate”，还是“应用内置翻译引擎”？



结论：



```text

已确认：P0 做内置翻译引擎。

```



实现含义：



- PDFMathTranslate / pdf2zh 随应用作为 engine bundle 分发。

- 主应用通过 subprocess 调用内置 `pdf2zh.exe`。

- 不把 PDFMathTranslate 内部源码直接揉进 UI 或 API 主逻辑。

- 保留外部 `pdf2zh` 路径作为高级选项，但不是默认体验。



已解决：



- 项目整体许可证已确认继续 AGPL-3.0。

- 首版完整包 / portable 包允许超过 1 GB，但运行时要求轻量，翻译引擎按需启动且不常驻。

- 首个可分发版采用 portable 完整包，随包携带内置 engine bundle；首次启动下载 engine 不是 P0 主路线。



### 24.2 首版目标平台只做 Windows，还是从第一天就要求 Windows / macOS / Linux？



结论：



```text

已确认：P0 只做 Windows。

```



实现含义：



- P0 engine bundle 使用 Windows x64 的 `pdf2zh.exe`。

- P0 打包、启动自检、路径处理、portable 包都按 Windows 优先实现。

- 代码结构仍保留跨平台抽象，P1/P2 再补 macOS / Linux engine bundle。

- 不把 macOS / Linux 打包问题放进 P0 阻塞项。



### 24.3 翻译输出视图，首版更重视 `dual.pdf` 还是 `mono.pdf`？



结论：



```text

已确认：视图 1 是原版论文；视图 2 是实时翻译任务生成的同排版翻译版。

```



实现含义：



- 视图 1 固定指向 `source.pdf`。

- 视图 2 默认指向翻译生成的同排版中文 PDF，优先使用 `mono.pdf` 或等价单语译文 PDF。

- `dual.pdf` 可作为额外查看选项，但不是双视图主默认。

- “实时翻译”在 P0 中定义为异步翻译任务实时显示进度，完成后展示同排版译文；P0 不承诺逐页流式回填 PDF。



### 24.4 AI 问答默认是否允许发送“当前页全文”给模型？



结论：



```text

已确认：AI 默认回答整篇论文；用户可以划段落或划句加入提示词。

```



实现含义：



- P0 需要抽取论文文本并建立轻量 chunk / FTS 索引。

- 默认问答 scope 为 `paper`。

- 划段落或划句时，选区作为用户问题的额外约束，不替代整篇论文上下文。

- 不能每次把整篇论文完整文本硬塞给模型，必须检索和截断。

- AI 回答仍必须带页码和来源片段。



### 24.5 首版问答是否要保存聊天记录？



结论：



```text

已确认：问答记录保留在本地。

```



实现含义：



- `qa_sessions` / `qa_messages` 是 P0 必做。

- 默认保存到本地 SQLite。

- 设置页需要提供清空问答记录入口。

- 不默认同步到云端。



### 24.6 API key 放在哪里？



结论：



```text

已确认：API key 放本地配置文件，并在设置中方便配置。

```



实现含义：



- P0 设置页必须支持 provider、base_url、model、API key 配置。

- UI 必须脱敏显示 API key。

- API key 不进日志，不进 Git，不进崩溃报告。

- P1 再考虑系统 keyring。



### 24.7 UI 风格更接近“豆包论文阅读”，还是更接近“专业 IDE / Zotero / PDF Expert”？



结论：



```text

已确认：UI 风格更专业。

```



实现含义：



- 视觉接近专业阅读器 / IDE / Zotero 类工具。

- 克制配色、高信息密度、工具栏清晰。

- 不做营销化 hero、大卡片堆叠或轻娱乐风格。

- AI 面板是专业阅读辅助，不抢占 PDF 主阅读区。



### 24.8 首版是否需要“论文库”，还是只做“打开单篇 PDF”？



结论：



```text

已确认：P0 做轻量化论文库。

```



实现含义：



- `papers` 表是 P0 必做。

- 支持最近打开、导入记录、阅读进度、翻译缓存、问答记录关联。

- 不做复杂集合、团队库、云同步。

- 标签和高级搜索放 P1。



### 24.9 是否接受首版没有 OCR，对扫描版 PDF 明确提示不支持？



结论：



```text

已确认：扫描版 PDF 难做，P0 先不支持；打开时必须明确提示不支持。

```



实现含义：



- 导入或打开 PDF 时检测是否有文本层。

- 无文本层时仍可尝试原文阅读，但翻译和 AI 问答必须明确提示“不支持扫描版，需要 OCR，当前版本未内置 OCR”。

- P0 不引入 OCRmyPDF / PaddleOCR。

- OCR 支持放 P1/P2。



### 24.10 是否要从第一版就做插件系统？



结论：



```text

已确认：插件 P0 只做接口，但接口要规范化。

```



实现含义：



- P0 不做动态插件加载，不引入插件市场。

- P0 必须规范 `TranslationEngine`、`LLMProvider`、`Parser` 等接口。

- 接口需要有类型定义、错误码、manifest/schema 和最小测试。

- P1/P2 再评估 pluggy 或真实插件系统。



### 24.11 开源许可证倾向是什么？



结论：



```text

已确认：项目整体继续 AGPL-3.0。

```



原因：



- 用户确认继续 AGPL-3.0。

- P0 已确认内置 PDFMathTranslate / pdf2zh / BabelDOC engine bundle。

- `pdf2zh` 与 `BabelDOC` 元数据均显示 AGPL-3.0。

- AGPL-3.0 可以允许别人使用、修改和商用，但要求派生版本继续开放源码，符合“防闭源套壳”的目标。



实现影响：



- 仓库 LICENSE。

- README 的许可证说明。

- engine bundle 的 license 收集。

- release notes 的第三方组件清单。

- 如果修改内置引擎源码，需要公开修改版源码和修改记录。

- 不再追求 MIT / Apache-2.0 主许可证。



### 24.12 翻译质量更优先“速度”还是“准确和术语一致”？



结论：



```text

已确认：准确度优先，但是不能特别慢。

```



实现含义：



- 默认 `PDF2ZH_CONTEXT_CHARS`。

- 默认线程数。

- prompt 策略。

- 是否内置术语表。

- P0 默认使用邻近上下文翻译，但需要提供快速模式或上下文关闭选项。

- 默认线程数建议为 2，默认 API 并发量建议为 2，用户可调；若出现限流再降级。

- 翻译任务必须显示预计耗时/进度，避免用户觉得卡死。



### 24.13 整篇论文问答的 P0 检索方式是什么？



结论：



```text

已确认：先用 SQLite FTS5 + 页码 / 章节 chunk。

```



实现含义：



- `paper_chunks` 是问答上下文的主内容表。

- `paper_chunks_fts` 是 FTS5 外部内容索引。

- chunk 不跨页合并，保证引用页码可回溯。

- 默认不引入 embedding、sqlite-vec、LanceDB、Chroma 或 Qdrant。

- 后续需要多论文语义搜索时，再评估 sqlite-vec 或 LanceDB。

- P0 的 ContextBuilder 自己实现，不引入 LangChain / LlamaIndex 做重型 RAG。



### 24.14 P0 用什么做 PDF 文本抽取和 chunk 生成？



结论：



```text

已确认：P0 主应用用 PyMuPDF 做文本抽取和页内 block / 段落切分，pypdf 只做页数、可打开性和测试校验。

```



实现含义：



- `PyMuPDFParser` 是 P0 默认 Parser。

- 使用 PyMuPDF page-level blocks / words / bbox 信息生成 `paper_chunks`。

- `pypdf` 不承担主文本抽取职责。

- PyMuPDF 抽取不到有效文本时按无文本层处理，明确提示扫描版暂不支持。

- 后续截图问答、图表框选、坐标定位可以复用 PyMuPDF 能力。



### 24.15 LLM Provider 首版支持范围是什么？



结论：



```text

已确认：内置 DeepSeek 预设，同时允许用户配置任意 OpenAI-compatible endpoint。

```



实现含义：



- P0 内置 DeepSeek provider preset。

- 设置页允许填写 `base_url`、`model`、`api_key`。

- Ollama、LM Studio、本地模型放 P1。



### 24.16 翻译和问答是否共用模型配置？



结论：



```text

已确认：分开配置。

```



实现含义：



- 设置结构区分 `translation_api` 和 `qa_api`。

- 两者可默认同为 DeepSeek，但不能在代码和数据库里强制共用。

- 翻译失败不应影响问答 provider，问答 provider 变更也不应影响翻译缓存判断。

- 两套 API 配置分开保存、分开脱敏显示、分开测试连接、分开调用。

- API key 存在 `%APPDATA%\DeepPaperReader\config\api-providers.local.json`，不写入 SQLite `settings` 表。



### 24.17 P0 是否需要术语表？



结论：



```text

已确认：加轻量术语表，并支持全局术语表。

```



实现含义：



- 支持全局术语表和论文级术语表。

- 字段至少包含 `scope`、`paper_id`、`term`、`translation`、`note`。

- 论文级术语优先于全局术语。

- 翻译 prompt 和问答术语解释都可引用术语表。

- P0 只做手动增删改，不做复杂自动术语挖掘。



### 24.18 论文导入是复制文件还是引用原路径？



结论：



```text

已确认：复制 PDF 到应用数据目录，保留 original_path 仅用于展示和打开所在文件夹。

```



实现含义：



- 主读取路径始终是应用数据目录里的 `source.pdf`。

- `original_path` 不参与后续读取和缓存命中。

- 原文件移动或删除不影响阅读、翻译结果、问答记录和阅读进度。

- Tauri 只负责打开文件选择器并拿到用户显式选择的 `source_path`。

- FastAPI `/papers/import` 是唯一落盘入口，负责校验 PDF、计算 sha256、复制到 library、创建或复用 `papers` 记录。

- 这样避免 Tauri 复制成功但后端建库失败造成孤儿文件。



### 24.19 翻译缓存命中规则是否要非常严格？



结论：



```text

已确认：不要过严。P0 采用核心命中 + 参数提示的两级缓存策略。

```



实现含义：



- 核心字段一致时默认允许复用最新成功译文。

- provider、model、prompt、术语表、context 参数不同只做 UI 提示，不强制失败。

- 页码范围、目标语言、输出类型不同必须新建翻译记录。

- 用户可手动选择强制重译。



### 24.20 P0 UI 默认布局是什么？



结论：



```text

已确认：默认三栏。

```



实现含义：



- 左侧为论文库 / 目录 / 翻译任务。

- 中间为 PDF 阅读区。

- 右侧为 AI 问答 / 摘要 / 笔记。

- 左右栏可折叠，宽度可拖拽并持久化；窄屏默认隐藏左栏。



### 24.21 P0 问答引用粒度做到什么程度？



结论：



```text

已确认：P0 做 page + quote，点击跳页；选区提问保存 rects。自动高亮 chunk 坐标放 P1。

```



实现含义：



- AI 回答引用至少包含页码和引用片段。

- 用户点击引用跳转到对应页。

- 如果问题来自选区，保存选区 rects。

- 不要求 P0 自动高亮 FTS 检索 chunk 的坐标。



### 24.22 P0 是否需要本地账号或加密库？



结论：



```text

已确认：不用。

```



实现含义：



- P0 不做本地账号系统。

- P0 不加密整个论文库。

- 继续保证 API key 脱敏、不进日志、不进 Git。

- 系统 keyring、库加密、隐私锁放 P1。



### 24.23 应用名称是什么？



结论：



```text

已确认：DeepPaperReader。

```



实现含义：



- 产品名和工程名统一先用 `DeepPaperReader`。

- Windows 用户数据目录使用 `%APPDATA%\DeepPaperReader\`。

- 后续仓库名、Tauri app identifier、窗口标题、README 都围绕该名称组织。



### 24.24 翻译任务并发策略是什么？



结论：



```text

已确认：同一时间只跑 1 个翻译任务，但单任务内部 API 并发可设置。

```



实现含义：



- 外层翻译任务串行，避免多个 pdf2zh 子进程抢内存和触发限流。

- 后续任务进入本地队列。

- 单任务内部保留 `thread_count` 和 `api_concurrency` 两个可调参数。

- 默认 `thread_count=2`，`api_concurrency=2`。

- 用户可在设置页按 provider 限额调高或调低 API 并发量。

- 并发参数必须记录进任务 manifest / log，便于复现和排障。



### 24.25 首版交付形态是什么？



结论：



```text

已确认：portable zip / portable 完整包。

```



实现含义：



- P0 不优先做安装器。

- portable 包包含桌面应用、PyInstaller FastAPI sidecar、内置 pdf2zh engine bundle。

- 适配 Windows 非管理员环境。

- 包体可超过 1 GB，但运行时仍要求轻量，翻译引擎按需启动。



### 24.26 发布版后端 sidecar 怎么打包？



结论：



```text

已确认：发布版用 PyInstaller 打包 FastAPI sidecar；开发期直接 Python。

```



实现含义：



- 开发期保留 Python / FastAPI 直接启动，方便调试。

- 发布版用户无需安装 Python。

- 优先 PyInstaller one-folder，不优先 one-file，避免启动解压拖慢冷启动。

- Tauri 负责启动和停止 sidecar，sidecar 只监听 `127.0.0.1`。



### 24.27 删除论文时如何处理关联数据？



结论：



```text

已确认：二次确认后删除该论文的 source.pdf、翻译结果、chunks、问答、论文级术语；全局术语表不删。

```



实现含义：



- 删除只影响应用数据目录内部副本和关联数据。

- 不删除用户原始路径里的 PDF。

- 删除范围包括 translations、translation jobs、paper_chunks / FTS、qa_sessions / qa_messages、阅读进度、论文级 glossary。

- 全局 glossary 保留。



### 24.28 V0 是否实现真实翻译和真实 LLM？



结论：



```text

已确认：V0 不做真实 pdf2zh 翻译，不做真实 LLM 调用。

```



实现含义：



- V0 只做工程骨架和可验证闭环。

- 翻译侧实现 `TranslationEngine` 接口和 `MockTranslationEngine`，验证任务创建、轮询、取消、失败、持久化。

- AI 侧实现 `LLMProvider` 接口和 `MockLLMProvider`，验证消息保存、选区上下文保存、mock citation 跳页。

- 真实 PDFMathTranslate / pdf2zh 翻译放到 V1。

- 真实 DeepSeek / OpenAI-compatible 问答、PyMuPDF chunk、SQLite FTS5 检索放到 V1。



### 24.29 V0 开发环境和 GitHub 状态是什么？



结论：



```text

已确认：先本地开发；GitHub 仓库尚未创建，不阻塞 V0。

```



实现含义：



- 当前仓库先初始化本地 Git，暂不配置 remote。

- `.gitignore` 必须排除 PDF、翻译输出、依赖目录、缓存、日志、SQLite 数据库和本地 API key 配置。

- GitHub 仓库创建后再添加 remote / push。

- V0 开发优先准备 Node.js、npm/pnpm、Python、uv、Rust/Cargo、WebView2。

- Windows 原生 Tauri 构建还需要 Microsoft C++ Build Tools；如果公司权限或安装器阻止安装，先用 Vite 浏览器版 UI + FastAPI 开发同一套接口，等 MSVC 补齐后再恢复 `tauri dev`。



## 25. 参考资料



- Tauri 官方文档：`https://v2.tauri.app/`

- PDF.js 官方仓库：`https://github.com/mozilla/pdf.js`

- FastAPI 官方文档：`https://fastapi.tiangolo.com/`

- PyMuPDF 官方仓库：`https://github.com/pymupdf/PyMuPDF`

- PDFMathTranslate 官方仓库：`https://github.com/PDFMathTranslate/PDFMathTranslate`

- PDFMathTranslate advanced usage：`https://github.com/PDFMathTranslate/PDFMathTranslate/blob/main/docs/ADVANCED.md`

- GROBID 官方仓库：`https://github.com/grobidOrg/grobid`

- sqlite-vec 官方仓库：`https://github.com/asg017/sqlite-vec`

- LanceDB 官方仓库：`https://github.com/lancedb/lancedb`

