# V0 / V1 / V2 路线图、测试与验收

[返回实现计划导航](../../实现计划.md)

## 版本分层

### V0：工程骨架版

V0 不是空骨架，而是可运行、可验证、可打包雏形。目标是先暴露 Tauri、FastAPI sidecar、SQLite、PDF.js、本地数据目录、任务状态机和设置页这些工程风险。

V0 做：

- Tauri + React + TypeScript 主窗口。
- FastAPI sidecar 由 Tauri 拉起，`/health` 可访问。
- SQLite + migration。
- `%APPDATA%\DeepPaperReader\` 数据目录。
- PDF 导入后复制为内部 `source.pdf`，写入 `papers` 表。
- PDF.js 打开导入后的 PDF。
- 三栏 UI 骨架。
- mock 翻译任务：排队、进度、取消、失败。
- mock QA provider：消息表、引用 UI、记录持久化。
- 设置页骨架：provider、API key 脱敏、线程数、API 并发。

V0 不做：

- 真实 pdf2zh 翻译。
- 真实 LLM 调用。
- PyMuPDF 真实 chunk 生成。
- FTS5 真实问答检索。
- 完整 portable 发布包。

V0 验收：

```text
打开应用 -> 导入 PDF -> 看到 PDF -> mock 翻译任务有进度
-> mock 问答能保存记录 -> 关闭再打开状态仍在
```

### V1：P0 可用版

V1 实现 P0，是第一版可日常使用的 DeepPaperReader。

V1 做：

- PyMuPDFParser 抽取文本并生成 `paper_chunks`。
- SQLite FTS5 整篇论文问答。
- DeepSeek / OpenAI-compatible 真实问答。
- 内置 pdf2zh engine bundle 真实翻译。
- 原文 / 译文双栏阅读。
- 扫描版 PDF 明确提示不支持。
- 全局 + 论文级术语表。
- 翻译任务外层单任务，内部 API 并发可配置。
- 两级翻译缓存。
- 删除论文完整清理关联数据。
- PyInstaller FastAPI sidecar + portable 完整包。

V1 验收：

```text
真实论文 PDF -> 导入 -> 阅读 -> 翻译 -> 双栏查看
-> 整篇问答 -> 引用跳页 -> portable 包在无开发环境机器上可运行
```

### V2：P1 增强版

V2 做 P1 体验增强和复杂能力。

V2 做：

- 标签、收藏、高级搜索。
- 批量翻译队列。
- 当前页 / 当前章节问答。
- 自动摘要、方法拆解、实验结论、局限性。
- 截图区域问答。
- 全局术语表增强和自动术语候选。
- Ollama / LM Studio。
- OCR 评估。
- 性能面板和更多自动化视觉回归。

## 15. 开发阶段

### V0-0：工程骨架

目标：

```text
Tauri 窗口能启动
FastAPI sidecar 能启动
React 能调用 /health
SQLite 初始化成功
```

任务：

- 初始化 monorepo。
- 创建 `apps/desktop`。
- 创建 `apps/api`。
- 配置 Tauri 启动 FastAPI sidecar；如果 Rust / MSVC 工具链暂时不可用，先用浏览器版 Vite UI + FastAPI 完成同一套前后端接口。
- 建立应用数据目录。
- 建立 SQLite migration。
- 添加基础日志。

验证：

```text
npm install
npm run tauri dev
GET http://127.0.0.1:<port>/health
```

### V0-1：PDF 导入与阅读

目标：

```text
能导入 PDF
能用 PDF.js 阅读
能选中文本
能记录最近阅读页码
```

任务：

- 文件选择器导入 PDF。
- Tauri 只负责选择文件路径和前端交互，不直接复制 PDF。
- FastAPI `/papers/import` 负责校验、计算 sha256、复制 PDF 到 library、创建或复用 `papers` 记录。
- PDF.js 渲染 source.pdf。
- 页码、缩放、搜索。
- 基础懒渲染。
- 选区文本提取。

验证：

- 打开 `2211.07804.pdf`。
- 快速滚动不明显卡死。
- 选中文本后能拿到 page + text。

### V0-2：mock 翻译任务

目标：

```text
从 UI 点击翻译
-> 后端创建任务
-> mock worker 推进 queued/running/succeeded/failed/cancelled 状态
-> UI 轮询并展示任务进度
```

任务：

- `TranslationEngine` 接口。
- `MockTranslationEngine` 实现。
- 创建任务、查询任务、取消任务。
- 日志落盘。
- 任务状态持久化。
- 设置页预留翻译 API 配置，不做真实调用。

验证：

- 创建 mock 翻译任务后能看到进度变化。
- 取消任务后状态变为 `cancelled`。
- mock 失败任务展示错误。
- 重启后任务历史仍可查询。

### V0-3：阅读布局与状态持久化

目标：

```text
三栏布局可用
原文 PDF 阅读稳定
阅读状态能保存
```

任务：

- 左论文库 / 中 PDF / 右 AI 面板。
- 左右栏折叠。
- 面板宽度拖拽并保存。
- 当前 paper、页码、缩放状态持久化。
- 预留原文 / 译文 / 对照视图状态，但 V0 不打开真实译文 PDF。
- 当前页状态持久化。

验证：

- 打开 source。
- 切换页码和缩放。
- 折叠左右面板。
- 关闭再打开恢复阅读位置和面板布局。

### V0-4：mock AI 问答

目标：

```text
右侧 AI 面板可输入问题
可保存问答消息
可展示 mock citation
选区可加入问题上下文
```

任务：

- `LLMProvider`。
- `MockLLMProvider`。
- `qa_sessions` / `qa_messages`。
- AI 侧栏。
- mock citations 跳页。
- 设置页预留 AI 问答 API 配置，不做真实调用。

验证：

- 不划选内容，问“这篇论文解决什么问题”，得到 mock 回答并保存。
- 选中文本后提问，消息里保存 selection text / page / rects。
- mock 引用可跳到对应页。
- 重启后问答历史仍在。

### V0-5：设置页与基础验证

目标：

```text
V0 可稳定演示完整骨架
```

任务：

- 设置页。
- 翻译 API 和 AI 问答 API 分开配置、分开脱敏显示、分开测试连接占位。
- 翻译失败提示。
- 任务取消。
- 最近文件。
- 错误边界。
- 空状态。
- 加载状态。
- 轻量性能统计。
- V0 不做完整 portable 发布包。

验证：

- 可配置翻译 API 和 AI 问答 API，但不会发起真实外部调用。
- 可导入、阅读、mock 翻译、mock 问答。
- 应用重启后数据仍在。

## 16. 测试计划

### 16.1 后端单元测试

覆盖：

- paper import。
- sha256 去重。
- mock translation job 状态流转。
- settings 读写。
- provider config 校验。
- 路径安全检查。
- qa session / message 持久化。

### 16.2 后端集成测试

V0 覆盖：

- 导入本地 PDF。
- 内部 `source.pdf` 存在。
- SQLite 记录正确。
- mock 翻译任务成功 / 失败 / 取消状态正确。
- mock QA 消息保存和读取正确。

V1 再覆盖：

- 调用 PDFMathTranslate 小样本。
- 输出文件存在。
- 输出 PDF 可打开。
- 失败任务状态正确。
- 取消任务能终止子进程。

### 16.3 前端测试

覆盖：

- PDF 打开。
- 页码跳转。
- 缩放。
- 选区工具条。
- 翻译任务状态轮询。
- AI 侧栏。

### 16.4 视觉与排版检查

排版检查不能只靠文本抽取。

V0 最低检查：

- PDF.js 能打开原文。
- 页数正确。
- 快速滚动时 UI 不明显卡死。
- 三栏布局在常见窗口尺寸下不重叠。

V1 最低检查：

- PDF.js 能打开原文、mono、dual。
- 页数正确。
- 随机抽查首页、方法页、实验表格页、参考文献页。
- 没有明显文字覆盖、公式错位、图表丢失。

P1 自动化：

- 用 Playwright 截图 PDF.js 渲染结果。
- 对关键测试 PDF 保存 baseline。
- 做页面尺寸、空白页、文本层存在性检查。

### 16.5 性能测试

样例：

- 10 页论文。
- 40 页论文。
- 100 页论文。
- 双栏论文。
- 公式密集论文。
- 图表密集论文。

关注：

- 打开时间。
- 翻页流畅度。
- 内存峰值。
- 翻译任务期间 UI 是否阻塞。
- 任务完成后内存是否回落。


## 22. V0 具体任务清单

建议从这些任务开始：

1. 新建仓库骨架。
2. 建立 Tauri + React + TypeScript 应用。
3. 建立 FastAPI 本地服务。
4. Tauri 启动时拉起 FastAPI sidecar。
5. React 调用 `/health`。
6. 实现导入 PDF。
7. 建立 SQLite `papers` 表。
8. 用 PDF.js 打开导入后的 PDF。
9. 实现页码、缩放和选区。
10. 实现 `TranslationEngine` 接口和 `MockTranslationEngine`。
11. UI 创建 mock 翻译任务并轮询状态。
12. 实现 `LLMProvider` 接口和 `MockLLMProvider`。
13. 实现 `qa_sessions` / `qa_messages` 持久化。
14. 实现右侧 AI 面板和 mock 引用跳页。
15. 实现设置页骨架，翻译 API 与 AI 问答 API 分开配置。

V0 完成标准：

```text
用一篇本地论文 PDF
-> 导入
-> 阅读
-> mock 翻译任务有进度、可取消、可失败展示
-> mock AI 问答可保存历史
-> 可选选区提问并保存 selection
-> mock 回答带页码引用并可跳页
-> 重启后论文、阅读位置、任务历史和问答历史仍在
```


