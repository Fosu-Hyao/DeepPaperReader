@echo off
if not defined DPR_PORTABLE_MSVC set "DPR_PORTABLE_MSVC=%USERPROFILE%\tools\portable-msvc\msvc"

if not exist "%DPR_PORTABLE_MSVC%\setup_x64.bat" (
  echo Missing portable MSVC setup: "%DPR_PORTABLE_MSVC%\setup_x64.bat"
  exit /b 1
)

call "%DPR_PORTABLE_MSVC%\setup_x64.bat"

set "PATH=%USERPROFILE%\.cargo\bin;%APPDATA%\Python\Python310\Scripts;%APPDATA%\npm;%PATH%"
set "DPR_DEV_SHELL=1"

where cl >nul 2>nul || (
  echo cl.exe is not available after loading portable MSVC.
  exit /b 1
)

where link >nul 2>nul || (
  echo link.exe is not available after loading portable MSVC.
  exit /b 1
)

if "%~1"=="" (
  echo DeepPaperReader dev shell ready.
  echo MSVC: %DPR_PORTABLE_MSVC%
  echo.
  cmd /k
  exit /b %ERRORLEVEL%
)

cmd /c %*
exit /b %ERRORLEVEL%
