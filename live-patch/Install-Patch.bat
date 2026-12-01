@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Chriz Easy BG / SoD Remix - Carried Companion Hotfix
echo   Target: v0.6.18 continuity fix (save-safe)
echo ============================================================
echo.

if not exist "chitin.key" (
  echo [ERROR] chitin.key was not found in this folder:
  echo   %cd%
  echo.
  echo Please use Chriz Easy BG -^> "Open game folder",
  echo extract ALL files from the ZIP right next to chitin.key,
  echo and run Install-Patch.bat from there.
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

echo Installing SoD Companion Continuity Hotfix v0.6.18...
echo.
"setup-csr_companion_hotfix.exe" --noautoupdate --no-exit-pause --skip-at-view --language 0 --use-lang en_US --force-install-list 100
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
  echo ============================================================
  echo   SUCCESS! The hotfix has been installed cleanly.
  echo   You can close this window and launch the game from Chriz Easy BG.
  echo ============================================================
) else (
  echo ============================================================
  echo   FAILED! Installer exited with code %EXIT_CODE%.
  echo   Check setup-csr_companion_hotfix.debug for details.
  echo ============================================================
)
echo.
pause
exit /b %EXIT_CODE%
