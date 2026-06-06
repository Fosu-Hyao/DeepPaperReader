# DeepPaperReader V0 开发环境

最后更新：2026-06-07

## 当前可用工具

- Node.js：`v25.3.0`
- npm：`11.6.2`
- pnpm：`11.5.2`
- Python：`3.10.4`
- uv：`0.11.3`
- Git：`2.53.0`
- Rust：`rustup 1.29.0`，`rustc/cargo 1.96.0`
- WebView2 Runtime：`149.0.4022.52`
- GitHub CLI：`2.93.0`，当前未登录，V0 本地开发暂不需要
- MSVC portable toolchain：默认 `%USERPROFILE%\tools\portable-msvc\msvc`，本机实际为 `D:\Users\hengyao.lian\tools\portable-msvc\msvc`

## V0 开发命令

V0 桌面端依赖当前使用 `apps/desktop/package-lock.json` + npm 管理。pnpm 在本机安装 `esbuild` 时出现过 Windows `EPERM rename`，所以 V0 不再使用 pnpm workspace 命令。

```cmd
scripts\dev-shell.cmd npm --prefix apps/desktop run build
scripts\dev-shell.cmd npm --prefix apps/desktop run tauri -- dev
scripts\dev-shell.cmd uv --directory apps/api run pytest -q
```

## 开发 shell

普通终端里不保证能直接找到 `cl.exe` / `link.exe`。开发前从仓库根目录运行：

```cmd
scripts\dev-shell.cmd
```

也可以用它包一条命令：

```cmd
scripts\dev-shell.cmd cl /Bv
scripts\dev-shell.cmd cargo -V
```

该脚本只在当前 shell 内加载 portable MSVC、Rust、npm 用户脚本目录、pnpm 和 uv 路径，不修改系统 PATH。

## MSVC 状态

官方 Visual Studio Build Tools 2022 安装未完成。失败原因不是包源缺失，而是公司机器当前权限不能写 Visual Studio 安装器需要的系统目录：

- winget 安装 `Microsoft.VisualStudio.2022.BuildTools` 失败，退出码 `5002`
- 日志：`D:\Users\hengyao.lian\AppData\Local\Temp\dd_bootstrapper_20260606235349.log`
- 关键错误：`0x80070005`，访问 `C:\ProgramData\Microsoft\VisualStudio\Packages\_bootstrapper` 被拒绝
- 权限验证：`C:\ProgramData\Microsoft` 对普通 `Users` 只有 `RX`，没有写权限

已采用低权限替代方案：使用 `portable-msvc.py` 从微软官方 VS / Windows SDK payload 解包到用户目录，生成 `setup_x64.bat`。脚本来源为 `mmozeiko/portable-msvc.py` gist，本机下载文件 SHA256 为 `295A6D7E3E6A7132199EC51224216B07C54AF29DF9C8BA9BF01166CE12451C0A`。这可以满足本机 V0 开发和 Tauri/Rust 编译验证，但它不是 Visual Studio Installer 的正式系统级安装。

如果后续要恢复官方安装路径，需要本地管理员或 IT 安装：

```cmd
winget install --id Microsoft.VisualStudio.2022.BuildTools --exact --accept-package-agreements --accept-source-agreements --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
```

或在 Visual Studio Installer 中安装 “Build Tools for Visual Studio 2022” 并勾选 “Desktop development with C++”。

## 验证命令

```cmd
scripts\dev-shell.cmd where cl
scripts\dev-shell.cmd where link
scripts\dev-shell.cmd cl /Bv
scripts\dev-shell.cmd rustc -Vv
scripts\dev-shell.cmd cargo -V
scripts\dev-shell.cmd npm -v
scripts\dev-shell.cmd uv --version
```
