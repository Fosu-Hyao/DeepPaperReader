# Current

- 2026-06-05 [verified_local] 已用 `D:\Users\hengyao.lian\tools\PDFMathTranslate\run-pdf2zh-academic-deepseek.cmd` 成功翻译一篇 diffusion 论文；测试对象为 `diffusion_papers_7day\02_guidance_class_condition\02_classifier_free_guidance_2207.12598.pdf`，输出双语版和纯中文版在同目录。
- 2026-06-05 [verified_local] 已实现并验证 PDFMathTranslate 方案B：DeepSeek 学术脚本默认启用邻近上下文翻译，当前上下文长度为上一段/下一段各 800 字符。实现计划在 `实现计划.md`，测试输出在 `diffusion_papers_7day\_translation_context_test`。
- 2026-06-06 [verified_local] 已将 `run-pdf2zh-academic-deepseek.cmd` 从 `gpt-5.5` 切回 DeepSeek；当前默认使用 `DEEPSEEK_BASE_URL=https://api.deepseek.com`、`DEEPSEEK_MODEL=deepseek-v4-flash`、`-s deepseek`，最小请求返回 200。
- 2026-06-06 [user_stated] 新目标是做开源、本地个人 AI 论文阅读应用；核心功能为翻译和 AI 问答，其中翻译后论文排版不能坏是最高优先级，体验重点是 UI 好看、交互丝滑、占用内存不大，并要求架构可扩展、优先复用成熟开源项目以加速开发。
- 2026-06-06 [from_doc] `实现计划.md` 已重写为完整应用实现计划，覆盖软件定位、P0/P1/P2 功能、Tauri/React/FastAPI/PDF.js/PDFMathTranslate 架构、数据模型、API、翻译引擎、AI 问答、UI、性能、测试、打包和风险；旧 PDFMathTranslate 方案B细节已作为本机基线保留在计划第 23 节。
- 2026-06-06 [from_doc] `实现计划.md` 第 14 节已补充模块级开源复用清单，明确 P0/P1/P2 各模块复用的 GitHub 仓库、用途、需要自写的胶水和暂不引入的框架；第 24 节新增 12 个待确认问题，用于继续收口首版实现边界。
- 2026-06-06 [user_stated] 用户确认 P0 做内置翻译引擎；`实现计划.md` 已更新为 PDFMathTranslate / pdf2zh 随应用作为 engine bundle 分发，主应用通过 subprocess 调用内置 `pdf2zh.exe`，外部 pdf2zh 路径仅作为高级选项。
- 2026-06-06 [code_inspection] 本机 PDFMathTranslate 便携目录约 1.6 GB；`pdf2zh-1.9.11.dist-info\METADATA` 和 `babeldoc-0.2.33.dist-info\METADATA` 均显示 `License-Expression: AGPL-3.0`，该事实已影响项目 AGPL-3.0 路线和内置 engine bundle 分发约束。
- 2026-06-06 [user_stated] 用户确认项目整体继续 AGPL-3.0；`实现计划.md` 已新增“许可证决策”小节，要求仓库根目录使用 AGPL-3.0 `LICENSE`，内置 engine bundle 保留 pdf2zh/BabelDOC 原 license、版本和修改记录，release notes 说明内置 AGPL 组件。
- 2026-06-06 [user_stated] 用户接受首版完整包 / portable 包超过 1 GB，但要求使用时轻量；`实现计划.md` 已更新为普通阅读/AI 问答不常驻加载翻译引擎，只有点击翻译时按需启动内置 `pdf2zh.exe` 子进程，结束后退出，且打包时不同时携带可运行 engine 目录和原始 zip。
- 2026-06-06 [user_stated] 用户确认 P0 产品边界：只做 Windows；视图 1 为原版，视图 2 为实时任务生成的同排版译文；AI 默认回答整篇论文，划段落/划句只作为额外提示约束；问答历史保存在本地；API key 存本地配置文件并可在设置页配置；UI 走专业阅读器风格；做轻量论文库；扫描版 PDF P0 不支持但打开时明确提示；插件 P0 只做规范接口；翻译准确度优先但不能特别慢。
- 2026-06-06 [user_stated] 用户确认整篇论文问答 P0 检索方式：先用 SQLite FTS5 + 页码 / 章节 chunk，不引入 embedding、sqlite-vec 或 LanceDB；后续需要多论文语义搜索时再评估 sqlite-vec 或 LanceDB。
- 2026-06-06 [user_stated] 用户确认 P0 PDF 文本抽取方案：主应用用 PyMuPDF 做文本抽取和页内 block / 段落切分，pypdf 只做页数、可打开性和轻量测试校验。
- 2026-06-06 [user_stated] 用户确认 P0 新一批实现边界：LLM Provider 内置 DeepSeek 预设并支持 OpenAI-compatible；翻译和问答 provider 分开配置；增加轻量术语表；导入 PDF 复制到应用数据目录并保留 `original_path` 展示；翻译缓存不要过严，采用核心命中 + 参数提示；UI 默认三栏且左右栏可折叠/拖拽/记忆；问答引用 P0 做 `page + quote` 点击跳页，选区保存 rects，自动高亮放 P1；P0 不做本地账号或整库加密。
- 2026-06-06 [user_stated] 用户确认应用名为 `DeepPaperReader`；P0 术语表支持全局术语表，并允许论文级术语覆盖全局术语；翻译任务外层同一时间只跑 1 个任务，但单任务内部 API 并发量可在设置里调整。
- 2026-06-06 [user_stated] 用户确认 P0 交付和删除策略：首版交付 portable zip / portable 完整包；开发期后端直接 Python，发布版 FastAPI sidecar 用 PyInstaller 打包；删除论文需二次确认，删除应用内 `source.pdf`、翻译结果、chunks/FTS、问答、论文级术语，全局术语表不删，也不删除原始路径 PDF。
- 2026-06-06 [from_doc] `实现计划.md` 已瘦身为导航索引，并补充“怎么读这套文档”和“按任务跳转”；详细计划拆到 `docs/plan/01-product-scope.md` 到 `docs/plan/10-decision-log.md`。后续任务应优先读取根导航，再按模块读取对应 plan 文件。
- 2026-06-06 [user_stated] 用户确认 V0 不做真实翻译 / 真实 LLM；`docs/plan/09-roadmap.md` 已统一为 V0 只做 mock 翻译任务、mock AI 问答、PDF 导入阅读、三栏 UI 和设置页骨架，真实 pdf2zh / 真实 DeepSeek 或 OpenAI-compatible 问答放到 V1。
- 2026-06-06 [user_stated] 用户确认 PDF 导入责任边界：Tauri 只负责文件选择器和前端交互，FastAPI `/papers/import` 是唯一落盘入口，负责校验、sha256、复制到 library、创建或复用 `papers` 记录；已同步到 `docs/plan/02-architecture.md`、`03-data-api.md`、`09-roadmap.md` 和 `10-decision-log.md`。
- 2026-06-06 [user_stated] 用户确认翻译 API 和 AI 问答 API 分开；已统一配置名为 `translation_api` 和 `qa_api`，配置文件为 `%APPDATA%\DeepPaperReader\config\api-providers.local.json`，API key 不写入 SQLite `settings`。
- 2026-06-07 [verified_local] V0 工具链已补装并验证：Rustup 1.29.0、rustc/cargo 1.96.0、pnpm 11.5.2、uv 0.11.3、WebView2 Runtime 149.0.4022.52、GitHub CLI 2.93.0 便携版；Node v25.3.0、npm 11.6.2、Python 3.10.4、Git 2.53 继续可用。GitHub CLI 当前未登录，V0 本地开发暂不需要。
- 2026-06-07 [verified_local] 官方 Microsoft Visual Studio BuildTools 2022 安装被当前公司机器权限阻塞：winget / 本地 layout 安装均因 `C:\ProgramData\Microsoft\VisualStudio\Packages\_bootstrapper` 写入被拒绝失败，退出码 5002 / `0x80070005`。已改用低权限 portable MSVC，路径为 `D:\Users\hengyao.lian\tools\portable-msvc\msvc`；通过 `scripts\dev-shell.cmd` 可找到 MSVC `cl.exe` / `link.exe`，并已通过最小 C 编译和 `cargo build` 烟测。
- 2026-06-06 [verified_local] 当前目录已初始化本地 Git，并新增 `.gitignore` 排除 PDF、`diffusion_papers_7day/`、依赖目录、构建输出、SQLite、日志、缓存和本地 API key 配置；GitHub 仓库未创建，当前未配置 remote。
- 2026-06-07 [verified_local] DeepPaperReader V0 骨架已实现并本地验证：Tauri + React 主窗口、FastAPI sidecar、SQLite migration、应用数据目录、FastAPI 负责 PDF 导入复制、PDF.js 原文阅读、三栏 UI、mock 翻译任务、mock QA、设置页骨架均已落地。验证对象为 `2211.07804.pdf`，导入后可在 `%APPDATA%\DeepPaperReader\library` 读取内部 `source.pdf`，mock 翻译生成 mono/dual PDF，mock QA 保存会话和消息。
- 2026-06-07 [verified_local] V0 simplify 已完成：前端从单个 `main.tsx` 拆为 `App.tsx`、`components/PdfReader.tsx`、`components/AiPane.tsx`、`components/SettingsPane.tsx` 和 `constants.ts`；后端 FastAPI startup 已从 deprecated `@app.on_event` 迁移到 lifespan；V0 代码审查和风险记录在 `docs/dev/v0-code-review.md`。

# Next

- 下一阶段进入 V1：接真实 pdf2zh / PDFMathTranslate subprocess、PyMuPDF chunk、SQLite FTS5 检索、真实 DeepSeek/OpenAI-compatible 翻译与问答。
- V1 前优先拆分后端 `services.py` 为 paper / translation / qa / settings 服务模块，并补严格 Pydantic provider schema、FTS5 trigger、任务恢复/清理策略和删除路径归属校验。
- 当前本机 V0 开发命令以 npm 为准，不再使用 pnpm workspace：`scripts\dev-shell.cmd npm --prefix apps/desktop run build`、`scripts\dev-shell.cmd npm --prefix apps/desktop run tauri -- dev`、`scripts\dev-shell.cmd uv --directory apps/api run pytest -q`。
- 批量翻译论文仍可继续复用 `D:\Users\hengyao.lian\tools\PDFMathTranslate\run-pdf2zh-academic-deepseek.cmd`；自动化调用需要给脚本喂入两行：参考文献起始页、线程数。
