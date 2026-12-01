@echo off
setlocal
cd /d "%~dp0"

if not exist "chitin.key" (
  echo [ERROR] chitin.key was not found in this folder:
  echo   %cd%
  echo.
  pause
  exit /b 1
)

if not exist "setup-csr_companion_hotfix.exe" (
  echo [ERROR] setup-csr_companion_hotfix.exe is missing in:
  echo   %cd%
  echo.
  pause
  exit /b 1
)

echo Uninstalling SoD Companion Continuity Hotfix v0.6.18...
echo.
"setup-csr_companion_hotfix.exe" --noautoupdate --no-exit-pause --skip-at-view --language 0 --use-lang en_US --force-uninstall-list 100
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
  echo ============================================================
  echo   UNINSTALLED cleanly. Original files were restored.
  echo ============================================================
) else (
  echo ============================================================
  echo   FAILED! Uninstaller exited with code %EXIT_CODE%.
  echo   Check setup-csr_companion_hotfix.debug for details.
  echo ============================================================
)
echo.
pause
exit /b %EXIT_CODE%
