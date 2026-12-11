@echo off
setlocal
cd /d "%~dp0.."
set "MOD=%CD%\mod"
set "OUT=%CD%\release\iky_tg-MusicPlayer"

echo === Music Player : assemble the Windows package ===
echo.

if not exist "%MOD%\InGamePanels\musicplayer.spb" (
  echo mod\InGamePanels\musicplayer.spb is missing: copy it from your Community folder or build it with the SDK.
  pause
  exit /b 1
)
if not exist "dist\MusicPlayerEngine\MusicPlayerEngine.exe" (
  echo Engine not found. Run build\build_windows.bat first.
  pause
  exit /b 1
)
for %%F in (docs\README.txt LICENSE.txt THIRD_PARTY_NOTICES.txt COPYING.txt engine\music_engine.py engine\music_player_app.py engine\app_common.py "engine\windows\Start Music Player.bat") do (
  if not exist %%F (
    echo Missing file: %%F
    if "%%F"=="COPYING.txt" echo Download https://www.gnu.org/licenses/gpl-3.0.txt and save it as COPYING.txt at the root of the repository.
    pause
    exit /b 1
  )
)

python build\make_layout.py >nul 2>nul || py build\make_layout.py >nul 2>nul

if exist "%OUT%" rmdir /s /q "%OUT%"
mkdir "%OUT%"

copy "%MOD%\manifest.json" "%OUT%\" >nul
copy "%MOD%\layout.json" "%OUT%\" >nul
xcopy "%MOD%\html_ui" "%OUT%\html_ui\" /E /I /Q /Y >nul
xcopy "%MOD%\InGamePanels" "%OUT%\InGamePanels\" /E /I /Q /Y >nul
if exist "%OUT%\InGamePanels\.gitkeep" del "%OUT%\InGamePanels\.gitkeep"
xcopy "dist\MusicPlayerEngine" "%OUT%\engine\" /E /I /Q /Y >nul
copy "docs\README.txt" "%OUT%\" >nul
copy "engine\windows\Start Music Player.bat" "%OUT%\" >nul
copy "THIRD_PARTY_NOTICES.txt" "%OUT%\" >nul
copy "LICENSE.txt" "%OUT%\" >nul
copy "COPYING.txt" "%OUT%\" >nul
mkdir "%OUT%\engine_source"
copy "engine\music_engine.py" "%OUT%\engine_source\" >nul
copy "engine\music_player_app.py" "%OUT%\engine_source\" >nul
copy "engine\app_common.py" "%OUT%\engine_source\" >nul

rem Remove personal settings and test music (never distribute music)
if exist "%OUT%\engine\music_folder.txt" del "%OUT%\engine\music_folder.txt"
if exist "%OUT%\engine\tracks" rmdir /s /q "%OUT%\engine\tracks"

echo Creating the zip...
powershell -NoProfile -Command "Compress-Archive -Path '%OUT%' -DestinationPath '%CD%\release\iky_tg-MusicPlayer_Windows.zip' -Force"

echo.
echo DONE.
echo Folder : %OUT%
echo Archive: %CD%\release\iky_tg-MusicPlayer_Windows.zip
echo.
echo Next, to make the single Windows+Linux zip: python build\make_combined_release.py
echo.
pause
