# DeepPaperReader

DeepPaperReader is a local-first Windows AI paper reader. V0 is a working skeleton for the desktop app, local API sidecar, paper library, PDF reading, mock translation jobs, mock QA, and settings.

## Current Status

V0 is implemented and verified locally. It intentionally does not include real pdf2zh translation, real LLM calls, PyMuPDF chunking, or SQLite FTS5 retrieval yet. Those are planned for V1.

## Tech Stack

- Desktop: Tauri 2, React, TypeScript, Vite
- PDF reading: PDF.js (`pdfjs-dist@4.10.38`)
- Local API: FastAPI
- Data: SQLite
- Tooling: npm, uv, Rust, portable MSVC on Windows

## Development

Run commands from the repository root.

```cmd
scripts\dev-shell.cmd npm --prefix apps/desktop run build
scripts\dev-shell.cmd npm --prefix apps/desktop run tauri -- dev
scripts\dev-shell.cmd uv --directory apps/api run pytest -q
```

The app stores local runtime data under `%APPDATA%\DeepPaperReader`.

## Documentation

- Plan entry: `实现计划.md`
- Detailed plans: `docs/plan/`
- V0 implementation log: `docs/dev/v0-implementation-log.md`
- V0 code review and risks: `docs/dev/v0-code-review.md`
- Development environment: `docs/dev/environment.md`

## License

AGPL-3.0. See `LICENSE`.
