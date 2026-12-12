@echo off
rem ncaa14-nx: makes deko3d_glsl.bin (the game's shaders for the Switch) from your own NCAA Football 14 files.
rem Drag the folder of your extracted disc onto this file, or run it and type the folder.
setlocal
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python 3 is needed: install it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^), then run this again.
  pause
  exit /b 1
)
set "GAME=%~1"
if "%GAME%"=="" set /p "GAME=Folder of your extracted NCAA Football 14 disc (it has default.xex and qkl_boot.AST): "
python "%~dp0tools\ncaa14_switch_shaders.py" --game "%GAME%"
echo.
pause
