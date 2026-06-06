# Knowledge

- 2026-06-07 [verified_local] V0 当前框架可扩展但仍是 skeleton：前端按 App / PDF 阅读 / AI 面板 / 设置面板拆分，后端为 FastAPI 路由 + services + db，Tauri 只保留文件选择和 sidecar 生命周期；真实 pdf2zh、真实 LLM、PyMuPDF chunk、FTS5 检索均在 V1。
- 2026-06-07 [verified_local] V0 主要风险记录在 `docs/dev/v0-code-review.md`：`services.py` 后续会膨胀、mock 翻译任务不可恢复、删除路径需要归属校验、FTS5 缺 triggers、Provider schema 仍是 `dict[str, Any]`、React App 状态编排未来需拆 hooks、PDF.js chunk 偏大、API 测试覆盖仍窄。
- 2026-06-07 [verified_local] 不建议现在引入复杂前端状态库、真实插件系统或过早后端接口抽象；V1 应先让真实 pdf2zh / PyMuPDF / LLM 代码落地，再按真实边界拆服务和接口。
