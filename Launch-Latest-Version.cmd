@echo off
setlocal
set "WAM_ROOT=%~dp0"

where uv >nul 2>&1
if errorlevel 1 (
  echo WAM requires uv. Install it from https://docs.astral.sh/uv/getting-started/installation/. 1>&2
  exit /b 1
)

pushd "%WAM_ROOT%"

if /I "%~1"=="edit" goto open_editor

uv run wam-codex %*
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%

:open_editor
shift
rem %%* does not follow SHIFT in cmd.exe, so forward the supported editor
rem arguments explicitly after removing the edit subcommand.
uv run python -m wam.editor_bridge "%~1" %2 %3 %4 %5 %6 %7 %8 %9
set "EXIT_CODE=%ERRORLEVEL%"
popd
exit /b %EXIT_CODE%
