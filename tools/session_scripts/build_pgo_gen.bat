@echo off
rem ncaa14-nx: the PGO training NRO (docs/building.md, step 1), copies in place, in a folder of its own.
setlocal
set "BUILD_DIR=D:\ncaa14\ncaa14-nx\app\out\switch-pgo-gen"
set "CMAKE_EXTRA=-DBANJO_PGO=generate -DBANJO_SWITCH_LTO=ON"
set "GUARD_FORMS=OFF"
set "IN_PLACE=ON"
set "JOBS=4"
call "D:\ncaa14\ncaa14-nx\tools\build_switch.bat"
