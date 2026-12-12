@echo off
rem The PC build (the copies hooked, the guard forms on), 2 jobs (the machine's memory limit).
rem From Git Bash, vcvars64 cannot find vswhere unless the VS Installer folder is on PATH.
set "JOBS=2"
set "PATH=C:\Program Files (x86)\Microsoft Visual Studio\Installer;%PATH%"
echo JOBS=%JOBS%
call D:\ncaa14\ncaa14-nx\tools\build_pc.bat
exit /b %ERRORLEVEL%
