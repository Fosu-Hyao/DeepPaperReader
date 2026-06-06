# V0 实现问题记录

最后更新：2026-06-07

## 已解决

- 2026-06-07 [desktop-pdfjs] `pdfjs-dist` 使用 `^5.4.394` 时实际安装到 5.7.x，Vite/WebView2 运行时出现 `Math.sumPrecise is not a function` 警告。处理：固定为 `pdfjs-dist@4.10.38`，并按 4.x 类型恢复 `pdfPage.render({ canvasContext, viewport })` 调用；重新构建通过，页面当前控制台无新增错误/警告。
- 2026-06-07 [desktop-tauri] Tauri Windows 构建首次失败，原因是 `src-tauri/icons/icon.ico` 缺失，`tauri-build` 需要该文件生成 Windows resource。处理：生成 V0 占位 `icon.ico`，并复用为 Vite `public/favicon.ico`，`cargo check` 和 `tauri dev` 后续通过。
- 2026-06-07 [validation] API 冒烟脚本最初用 `HEAD /translations/{job_id}/file/mono` 检查译文文件，接口只实现 `GET`，返回 405。处理：验证脚本改为 `GET` 下载到临时目录检查文件大小；不是 API 功能缺陷。
- 2026-06-07 [desktop-deps] `pnpm install` 在 Windows 上两次卡在 `esbuild` 的 `EPERM rename ... esbuild_tmp -> esbuild`，即使用 `--package-import-method=copy` 仍失败。处理：清理失败的依赖目录后，改为在 `apps/desktop` 使用 `npm install`；Tauri `beforeDevCommand` / `beforeBuildCommand` 和根目录桌面端脚本同步切到 npm。后续若继续用 pnpm，需要先定位安全软件或文件占用问题。
- 2026-06-07 [simplify] V0 simplify 检查发现前端 `main.tsx` 过大，混合了 App 状态、PDF 渲染、AI 面板和设置面板；处理：拆分为 `App.tsx`、`components/PdfReader.tsx`、`components/AiPane.tsx`、`components/SettingsPane.tsx` 和 `constants.ts`，并重新构建通过。
- 2026-06-07 [backend-lifespan] FastAPI `@app.on_event("startup")` 产生 deprecation warning；处理：改为 `lifespan` async context manager，后端测试 warning 从 3 条降到 1 条，仅剩 TestClient/httpx 兼容 warning。
- 2026-06-07 [backend-test] 后端导入测试最初用手写字节生成“最小 PDF”，pypdf 返回 `startxref not found`，导致 `/papers/import` 返回 400。根因是测试 fixture 不是有效 PDF，不是导入接口缺字段。处理：改用 `pypdf.PdfWriter` 生成有效 PDF fixture。
- 2026-06-07 [backend-task] `create_translation_job` 内部使用 `asyncio.create_task` 推进 V0 mock 翻译任务。FastAPI 同步 endpoint 默认可能在线程池执行，后续会导致无运行事件循环。处理：将创建翻译任务的 endpoint 改为 `async def`，让 mock task 在事件循环内创建。
- 2026-06-07 [backend-test] `TestClient(app)` 未作为上下文管理器使用时没有触发 startup migration，`/papers/import` 访问 SQLite 时出现 `no such table: papers`。处理：测试改为 `with TestClient(app) as client:`，确保 lifespan/startup 运行。
- 2026-06-07 [backend-db] `import_paper` 在事务未提交时调用 `get_paper()`，新连接读不到当前事务中新插入的 paper。处理：事务内只写入并记录 `paper_id`，提交后再读取返回。

## 未解决

- 暂无。

## 待验证

- V1 前需要把 PDF.js 相关 chunk 做按需加载或接受当前 500KB+ build warning；V0 功能不阻塞。
- V1 前需要处理 `fastapi.testclient` / `httpx` 的 Starlette deprecation warning；V0 功能不阻塞。

## 已验证

- 2026-06-07 [verified_local] `npm run build` 通过，Vite 产物可生成。
- 2026-06-07 [verified_local] `cargo check` 通过，portable MSVC + Rust/Tauri 编译链路可用。
- 2026-06-07 [verified_local] `uv run pytest -q` 通过，后端 V0 API 测试 1 passed，仍有 FastAPI/TestClient deprecation warnings。
- 2026-06-07 [verified_local] `npm run tauri -- dev` 能启动 Tauri 壳、Vite dev server、WebView2 和 FastAPI sidecar；端口 `127.0.0.1:5173` / `127.0.0.1:8765` 均监听。
- 2026-06-07 [verified_local] 使用 `2211.07804.pdf` 完成 API 冒烟：导入复制到 `%APPDATA%\DeepPaperReader\library`，mock 翻译生成 mono/dual PDF，mock QA 保存会话和两条消息。
- 2026-06-07 [verified_local] 使用 Playwright 打开 Vite UI，确认三栏、论文列表、翻译任务、问答消息可见，PDF canvas 渲染尺寸为 `765 x 990`，当前页面无新增错误/警告。
