@echo off
setlocal
cd /d "%~dp0.."
echo === Music Player : build the engine (Windows) ===
echo.
where python >nul 2>nul
if %errorlevel%==0 (set PY=python) else (set PY=py)
%PY% -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
  echo PyInstaller not found. Install it with: pip install pyinstaller
  pause
  exit /b 1
)
%PY% -c "import pystray, PIL, pygame, websockets, sv_ttk" >nul 2>nul
if errorlevel 1 (
  echo Missing module. Install them with: pip install pygame websockets mutagen pystray pillow sv-ttk
  pause
  exit /b 1
)
if not exist engine\music_engine.py (
  echo engine\music_engine.py not found.
  pause
  exit /b 1
)
if not exist engine\music_player_app.py (
  echo engine\music_player_app.py not found.
  pause
  exit /b 1
)
set "ICON="
if exist engine\MusicPlayer.ico set ICON=--icon "%CD%\engine\MusicPlayer.ico"
%PY% -m PyInstaller --noconfirm --clean --onedir --windowed --name MusicPlayerEngine %ICON% --paths "%CD%\engine" --distpath dist --workpath build_tmp --specpath build_tmp --collect-submodules websockets --collect-submodules mutagen --collect-submodules pystray --collect-data sv_ttk "%CD%\engine\music_player_app.py"
if errorlevel 1 (
  echo.
  echo BUILD ERROR. Copy the text above.
  pause
  exit /b 1
)
echo.
echo DONE. The program is here:
echo %CD%\dist\MusicPlayerEngine\MusicPlayerEngine.exe
echo.
pause
