@echo off
call "D:\ncaa14\ncaa14-nx\tools\pc_env.bat" || exit /b 1
cmake -S "D:/ncaa14/ncaa14-nx/sdk" -B "D:/ncaa14/ncaa14-nx/out/host" -G Ninja -DCMAKE_BUILD_TYPE=Release %REX_CMAKE_COMPILERS% -DREXGLUE_ENABLE_TRACY=OFF
