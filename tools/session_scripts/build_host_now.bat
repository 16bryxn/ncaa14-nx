@echo off
call "D:\ncaa14\ncaa14-nx\tools\pc_env.bat" || exit /b 1
cmake --build "D:/ncaa14/ncaa14-nx/out/host" --target rexglue -j 4
