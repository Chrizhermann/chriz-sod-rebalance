@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Chriz Easy BG / SoD Remix - Carried Companion Hotfix
echo   Target: v0.6.18-fix3 (Companion Continuity + Bridgefort & Bridge Fix)
echo ============================================================
echo.

if not exist "chitin.key" if exist "..\chitin.key" if exist "CSR_COMPANION_HOTFIX\setup-csr_companion_hotfix.tp2" (
  echo [INFO] Extracted into a subfolder inside the game directory - copying patch files up to game folder...
  copy /Y "setup-csr_companion_hotfix.exe" "..\" >nul
  copy /Y "Install-Patch.bat" "..\" >nul
  copy /Y "Uninstall-Patch.bat" "..\" >nul
  copy /Y "README.md" "..\" >nul
  if exist "WEIDU-LICENSE.txt" copy /Y "WEIDU-LICENSE.txt" "..\" >nul
  xcopy "CSR_COMPANION_HOTFIX" "..\CSR_COMPANION_HOTFIX\" /E /I /Y >nul
  cd /d ".."
)

if not exist "chitin.key" (
  echo [ERROR] chitin.key was not found in this folder:
  echo   %cd%
  echo.
  echo Please use Chriz Easy BG -^> "Open game folder",
  echo extract ALL files from the ZIP right next to chitin.key,
  echo and run Install-Patch.bat from there.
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

findstr /I /C:"EndCutSceneMode" "CSR_COMPANION_HOTFIX\payload\baf\csr115\arrival.baf" >nul 2>&1
if not "%ERRORLEVEL%"=="0" (
  echo [ERROR] Outdated hotfix payload detected in:
  echo   %cd%\CSR_COMPANION_HOTFIX\payload\baf\csr115\arrival.baf
  echo.
    echo Please extract ALL files from CSR_COMPANION_HOTFIX-v0.6.18-fix3-windows.zip
  echo directly into the game folder and overwrite all existing files.
  echo.
  if not defined CSR_HOTFIX_NOPAUSE pause
  exit /b 1
)

:check_running
tasklist /FI "IMAGENAME eq Baldur.exe" 2>nul | find /I "Baldur.exe" >nul
if "%ERRORLEVEL%"=="0" (
  echo [WAIT] Baldur's Gate ^(Baldur.exe^) is still running!
  echo   BG2:EE caches cutscene scripts in memory, so reloading a save is NOT enough.
  echo   Please completely QUIT the game to desktop first, then press any key here...
  echo.
  pause
  goto :check_running
)

echo Installing SoD Companion Continuity Hotfix v0.6.18-fix3...
echo.
"setup-csr_companion_hotfix.exe" --noautoupdate --no-exit-pause --skip-at-view --language 0 --use-lang en_US --force-install-list 100
set "EXIT_CODE=%ERRORLEVEL%"

if "%EXIT_CODE%"=="0" (
  if exist "override\cs115saa.bcs" (
    findstr /C:"122OB" "override\bdcut24.bcs" >nul 2>&1
    if "%ERRORLEVEL%"=="0" (
      echo [VERIFIED] Bridgefort Wardstone re-entry fix is active in override\bdcut24.bcs.
    ) else (
      echo [ERROR] override\bdcut24.bcs is missing the Bridgefort Wardstone re-entry block.
      set "EXIT_CODE=2"
    )
  )
)

echo.
if "%EXIT_CODE%"=="0" (
  echo ============================================================
  echo   SUCCESS! ^(v0.6.18-fix3^) The hotfix has been installed cleanly.
  echo   You can close this window and launch the game from Chriz Easy BG.
  echo ============================================================
) else (
  echo ============================================================
  echo   FAILED! Installer exited with code %EXIT_CODE%.
  echo   Check setup-csr_companion_hotfix.debug for details.
  echo ============================================================
)
echo.
if not defined CSR_HOTFIX_NOPAUSE pause
exit /b %EXIT_CODE%
