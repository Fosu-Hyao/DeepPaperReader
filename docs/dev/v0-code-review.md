# V0 代码审查与风险说明

最后更新：2026-06-07

## 当前结论

V0 骨架已经能支撑下一阶段开发：Tauri 负责 Windows 桌面壳和文件选择，FastAPI 作为唯一数据落盘入口，SQLite 保存论文、翻译任务、问答、设置骨架，React 三栏 UI 已拆成可继续扩展的面板组件。当前代码仍是 V0 skeleton，不应误认为已经具备真实 pdf2zh 翻译、真实 LLM、PyMuPDF chunk 或 FTS5 检索。

## 已做的 simplify

- 前端入口从单个 `main.tsx` 拆为 `App.tsx`、`components/PdfReader.tsx`、`components/AiPane.tsx`、`components/SettingsPane.tsx` 和 `constants.ts`。入口文件现在只负责挂载 React。
- 后端启动逻辑从 FastAPI deprecated `@app.on_event("startup")` 改为 `lifespan`，减少后续测试和升级噪声。
- 桌面依赖统一为 npm + `package-lock.json`，删除 pnpm workspace 文件，避免 V0 开发命令和真实可用依赖管理方式不一致。
- `pdfjs-dist` 固定为 `4.10.38`，避免 5.x 在当前 WebView2/Vite 运行时出现 `Math.sumPrecise` 兼容警告。

## 框架是否优雅

当前框架是务实可扩展的，不是过度设计：

- 前端 UI 层按用户可见区域拆分，后续加“译文视图”“术语表”“PDF 目录”“设置子页”时可以继续在 `components/` 下纵向扩展。
- API 客户端集中在 `src/api.ts`，V1 替换 mock 翻译和 mock QA 时，前端可以尽量不改数据访问入口。
- 后端路由在 `app/main.py`，业务逻辑在 `app/services.py`，数据库 schema 在 `app/db.py`，对 V0 规模够清楚。
- Tauri `src/main.rs` 只做文件选择和 sidecar 生命周期，暂未把业务逻辑塞进 Rust，符合 Windows 轻量壳定位。

## 可拓展性评价

可拓展点已经留出：

- 翻译：`translation_jobs` 已包含 engine/provider/model/pages/thread/api_concurrency/context/output/log 字段，V1 可把 `run_mock_translation_job` 替换为 pdf2zh subprocess runner。
- 问答：`qa_sessions` / `qa_messages` / `paper_chunks` / `paper_chunks_fts` 表已存在，V1 可接 PyMuPDF chunk + SQLite FTS5。
- 设置：`translation_api` 和 `qa_api` 已分离，API key 存本地 JSON，不写入 SQLite。
- PDF：`PdfReader` 已单独封装，后续可扩展原文/译文双视图、页码同步、选区 rect 保存和译文 PDF 切换。

## 代码风险

- `services.py` 后续会继续膨胀。V1 接真实 pdf2zh、PyMuPDF 和 LLM 前，应拆出 `paper_service.py`、`translation_service.py`、`qa_service.py`、`settings_service.py`。
- 当前 mock 翻译用 `asyncio.create_task`，适合开发期，但发布版如果进程退出或崩溃，任务不会恢复。V1 需要可恢复任务状态和启动时任务清理策略。
- `delete_paper()` 直接删除库内论文目录；V0 已按应用数据目录设计，但 V1 增加更多产物前应增加路径归属校验，避免误删非库目录。
- SQLite FTS5 表已建，但还没有 triggers 同步 `paper_chunks`，V1 实现 chunk 写入时必须补一致性策略。
- `ApiProviderConfig` 仍是 `dict[str, Any]`，V1 接真实 API 前应改成严格 Pydantic schema，避免设置页写入无效字段。
- React `App.tsx` 仍承担较多状态编排。V1 增加双视图、术语表、目录后，应拆出 `usePapers`、`useTranslationJobs`、`useQaSession` 等 hooks。
- 构建产物仍提示主 JS chunk 超过 500KB，主要来自 PDF.js。V0 可接受；V1 若强调启动速度，应把 PDF 阅读器按需加载。
- 现在的 V0 API 测试只有一条纵向冒烟，覆盖面不够。V1 应增加导入失败、删除、取消任务、设置脱敏、扫描版提示、重复导入等测试。

## 不建议现在做的重构

- 不建议现在引入复杂前端状态库。V0 状态范围还小，React state 足够；等 V1 真实任务和多视图复杂起来再评估 Zustand。
- 不建议现在把后端拆成大量抽象接口。真实 pdf2zh / PyMuPDF / LLM 代码还没接入，过早抽象容易错。
- 不建议现在做插件系统实现。P0/P1 先把接口契约稳定，再引入真实插件加载。
