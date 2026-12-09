@echo off
setlocal
cd /d "%~dp0"

if not exist "chitin.key" (
  echo [ERROR] chitin.key was not found in this folder:
  echo   %cd%
  echo.
  if not defined CSR_HOTFIX_NOPAUSE pause
  exit /b 1
)

if not exist "setup-csr_companion_hotfix.exe" (
  echo [ERROR] setup-csr_companion_hotfix.exe is missing in:
  echo   %cd%
  echo.
  if not defined CSR_HOTFIX_NOPAUSE pause
  exit /b 1
)

:check_running
tasklist /FI "IMAGENAME eq Baldur.exe" 2>nul | find /I "Baldur.exe" >nul
if "%ERRORLEVEL%"=="0" (
  echo [WAIT] Baldur's Gate ^(Baldur.exe^) is still running!
  echo   Please completely QUIT the game to desktop first, then press any key here...
  echo.
  pause
  goto :check_running
)

echo Uninstalling SoD Companion Continuity Hotfix v0.6.18-fix3...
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
if not defined CSR_HOTFIX_NOPAUSE pause
exit /b %EXIT_CODE%
