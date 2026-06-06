# 性能、安全、日志与打包

[返回实现计划导航](../../实现计划.md)

## 13. 内存与性能策略

### 13.1 PDF 渲染

- PDF.js 只渲染可见页和前后 1-2 页。
- 页面离开视口一段距离后销毁 canvas。
- 缩放时取消过期渲染任务。
- 快速滚动时使用占位页，停止后再渲染高清 canvas。
- 缩略图单独低分辨率缓存。

### 13.2 翻译任务

- 默认同一时间只跑 1 个翻译任务，其他翻译任务排队。
- 单任务线程数默认 2，用户可调到 4。
- 单任务内部 API 并发量可设置，默认 2，允许用户按 provider 限额调高或调低。
- API 并发量和 pdf2zh 线程数都必须进任务 manifest 和日志，便于复现。
- 遇到 429 或 provider 限流，不自动无限重试；任务失败并给出原因。
- 日志写文件，不把完整日志塞进前端状态。
- 首版允许安装包 / portable 包体积超过 1 GB，但运行时必须轻量。
- 应用启动和普通阅读时不启动 `pdf2zh.exe`，不 import PDFMathTranslate，不加载 engine bundle 里的 Python 依赖。
- 只有用户发起翻译时才启动内置 `pdf2zh.exe` 子进程。
- 翻译任务完成、失败或取消后，必须终止子进程并释放资源。
- 不启动 PDFMathTranslate 自带 Gradio WebUI。

### 13.3 AI 问答

- P0 默认支持整篇论文问答，但不建立重型全量 embedding，避免导入论文时长时间卡顿。
- 导入或首次问答时抽取论文文本，建立轻量 chunk / FTS 索引。
- 问答上下文按需检索和组装。
- 大段文本要截断，并在 prompt 中明确截断范围。
- 对话历史只传最近必要轮次，不把整段聊天无限带入。
- 问答记录默认保存到本地 SQLite，并在设置里提供清空入口。
- API key P0 存本地配置文件，通过设置页配置；必须脱敏显示，不写入日志，不提交 Git。

### 13.4 目标性能

这些是目标，不是当前已验证结论：

- 冷启动：3 秒内看到主窗口。
- 打开 40 页 PDF：2 秒内看到第一页。
- 普通阅读内存：尽量控制在 500 MB 以内。
- 翻译时 UI 不阻塞。
- 100 页 PDF 快速滚动时不出现持续性内存增长。
- 默认整篇论文问答首次索引不能明显阻塞阅读；必要时异步索引并显示状态。


## 17. 配置设计

设置页分为：

### 17.1 翻译设置

- 内置 PDFMathTranslate engine bundle 状态。
- 外部 PDFMathTranslate / pdf2zh 路径高级选项。
- 独立的 `translation_api` 配置。
- 翻译 base_url / model / API key。
- 默认源语言。
- 默认目标语言。
- 默认线程数。
- 默认 API 并发量。
- 默认上下文长度。
- 默认是否忽略缓存。
- prompt 文件路径。
- 术语表注入开关。

### 17.2 AI 问答设置

- 独立的 `qa_api` 配置。
- 问答 base_url / model / API key。
- max context chars。
- temperature。
- 是否保存聊天记录，P0 默认保存到本地 SQLite。
- 是否默认启用整篇论文问答。
- 是否启用术语表辅助解释。

P0 配置边界：

- 翻译 API 和 AI 问答 API 分开配置、分开保存、分开测试连接、分开调用。
- 两者可以默认填同一套 DeepSeek 参数，但不能在代码或数据结构里强制共用。
- API key 存在 `%APPDATA%\DeepPaperReader\config\api-providers.local.json`，不写入 SQLite `settings` 表。
- SQLite `settings` 表只保存非敏感 UI 设置和普通偏好。
- V0 设置页只保存和脱敏展示配置，不发起真实外部模型调用；V1 再实现真实测试连接。

### 17.3 阅读设置

- 默认视图：视图 1 原版论文，视图 2 同排版翻译版。
- 默认缩放。
- 是否打开上次阅读位置。
- 双栏同步模式。
- 主题。

### 17.4 隐私设置

- 是否允许整篇论文问答索引参与上下文组装。
- 是否允许把选区外的整篇检索结果发送给模型。
- 是否允许发送当前页和相邻页补充上下文。
- 是否保存问答记录，P0 默认保存。
- 一键清理缓存。

## 18. 日志与排障

日志分层：

```text
app.log          桌面应用生命周期
api.log          后端 API
translation.log  每个翻译任务独立日志
llm.log          LLM 调用元信息，不记录 API key
```

日志原则：

- 记录任务 id、paper id、模型名、耗时、状态。
- 不记录 API key。
- 不记录完整 PDF 文本。
- LLM 请求内容默认不进日志；如需 debug，用户手动开启并明确提示。
- 错误信息要能定位到配置、网络、模型、PDF、翻译引擎哪一层。

## 19. 安全与隐私

- P0 不做本地账号系统。
- P0 不加密整个论文库。
- API key 不写入 Git。
- API key 不写入普通日志。
- 不把 PDF 自动上传到应用作者服务器。
- 本地 FastAPI 只监听 `127.0.0.1`。
- 本地 API 端口随机或由 Tauri 管理。
- 文件访问只允许应用数据目录和用户显式选择的文件。
- 删除论文时必须二次确认；只删除应用数据目录内的该论文副本和关联数据，不静默删除用户原始文件。

## 20. 打包策略

### 20.1 MVP 开发版

开发版要求用户本机已有：

- Node.js / npm；可选 pnpm。
- Rust / Cargo / Tauri 环境；Windows 原生 Tauri 构建还需要 MSVC Build Tools 和 WebView2 Runtime。
- Python。
- V0 不需要 PDFMathTranslate 或 pdf2zh；V1 接真实翻译时再需要内置 engine bundle 或外部调试路径。

优点：

- 快速开发。
- 便于调试。

缺点：

- 安装门槛高。

V0 开发 fallback：

- 如果 Rust / MSVC 工具链暂时不可用，先用 Vite 浏览器版 UI + FastAPI 完成同一套前后端接口。
- 该 fallback 只影响桌面壳，不改变后端 API、SQLite schema、PDF 导入和 mock 任务状态机。

### 20.2 首个可分发版

已确认方案：

- Tauri 打包桌面应用。
- 发布版 FastAPI sidecar 使用 PyInstaller 打包，用户无需自行安装 Python。
- PDFMathTranslate / pdf2zh 作为内置 engine bundle 分发。
- 内置 bundle 采用独立目录，不直接混入主应用源码。
- 设置页保留“外部 pdf2zh 路径”高级选项，仅用于开发、调试、用户自带新版引擎或减小安装体积的特殊场景。

已确认首版分发形态：

```text
portable 完整包：
  app + PyInstaller FastAPI sidecar + 内置 pdf2zh engine bundle，可移动目录运行
```

暂不作为 P0 主交付：

```text
标准安装包：
  app + PyInstaller FastAPI sidecar + 内置 pdf2zh engine bundle

轻量安装包：
  app + PyInstaller FastAPI sidecar，不含 engine bundle，首次启动后引导下载
```

P0 先只做 `portable 完整包`。它适合 Windows 非管理员环境，最利于验证“下载即能翻译”的产品体验，也最容易定位路径问题。

PyInstaller 约束：

- 开发期直接运行 Python / FastAPI，方便调试。
- 发布版用 PyInstaller 打包 FastAPI sidecar。
- 优先使用 one-folder 形态，而不是 one-file，避免每次启动解压导致冷启动变慢。
- 打包后由 Tauri 启动 / 停止 sidecar，并只监听 `127.0.0.1`。

已确认：

- 首版完整包 / portable 包可以超过 1 GB。
- 用户体验必须轻量：普通阅读和 AI 问答不应常驻加载翻译引擎。
- 翻译引擎只在用户点击翻译后以独立子进程按需启动，结束后退出。
- 打包时不能同时携带可运行 engine 目录和原始 `pdf2zh-v1.9.11-with-assets-win64.zip`，避免重复占用约 520 MB。

内置 engine bundle 的打包要求：

- 打包前生成 `engine/pdf2zh/manifest.json`。
- 打包前复制 license 文件到 `engine/pdf2zh/licenses/`。
- 打包后运行 `pdf2zh.exe --help` 自检。
- 打包后用小样本 PDF 跑 1-3 页翻译回归。
- 安装包或 release notes 明确说明内置 pdf2zh / BabelDOC 的 AGPL-3.0 许可证。
- 不把用户 API key、日志、缓存、翻译结果打进安装包。

### 20.3 后续增强版

可选：

- 引擎 bundle 独立更新，不必更新整个桌面应用。
- 应用内检测 engine 新版本。
- 允许用户选择 `stable` / `experimental` 翻译引擎。
- 提供 Windows / macOS / Linux 分平台 engine bundle。
- 提供只更新 prompt / provider 配置的小补丁包。

## 21. 风险清单

### 21.1 PDF 排版仍可能失败

风险：

- 某些 PDF 字体特殊。
- 扫描版 PDF。
- 多栏复杂 layout。
- 图表 caption、公式位置复杂。

应对：

- 保留原文。
- 翻译失败或排版异常时可重新设置参数。
- 支持切换 PDFMathTranslate fast / precise / BabelDOC 等模式。
- 建立测试集，持续记录失败案例。

### 21.2 PDFMathTranslate 上游变化

风险：

- CLI 参数变化。
- 输出命名变化。
- v1/v2 引擎差异。

应对：

- 封装 `PDFMathTranslateEngine`，不要让 UI 直接依赖 CLI。
- 启动时检测版本。
- 输出文件用 manifest 记录。
- 上游升级前跑回归测试。

### 21.3 本地打包复杂

风险：

- Tauri + Python sidecar + pdf2zh + 模型资产打包复杂。

应对：

- MVP 先允许用户配置外部 pdf2zh 路径。
- 后续再做内置运行时。
- 保持 API 和引擎路径配置化。

### 21.4 AI 回答幻觉

风险：

- 模型根据常识补全论文没有说的内容。

应对：

- P0 所有回答必须带引用。
- 上下文不足时要求模型说明不足。
- UI 显示“基于整篇论文检索结果 / 选区约束 / 页码引用”。
- 不把 FTS5 未命中的回答伪装成已有论文依据。

### 21.5 内存失控

风险：

- PDF.js canvas 多页常驻。
- 双栏阅读同时渲染两个 PDF。
- 翻译任务和阅读任务抢资源。

应对：

- 页面虚拟化。
- canvas 回收。
- 双栏只渲染当前页附近。
- 后端任务限并发。
- 增加性能回归测试。


