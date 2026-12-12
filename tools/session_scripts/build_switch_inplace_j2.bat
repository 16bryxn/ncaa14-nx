@echo off
rem The shipping Switch build: copies in place, 2 jobs (the machine's memory limit).
set "JOBS=2"
set "IN_PLACE=ON"
echo JOBS=%JOBS% IN_PLACE=%IN_PLACE%
call D:\ncaa14\ncaa14-nx\tools\build_switch.bat
exit /b %ERRORLEVEL%
