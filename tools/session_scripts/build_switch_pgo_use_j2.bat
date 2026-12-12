@echo off
rem Run 8's NRO: PGO use (pgo-inplace\, run 7's console training) and LTO, copies in place, the NRO's own shaders.
setlocal
set "JOBS=2"
set "IN_PLACE=ON"
set "GUARD_FORMS=OFF"
set "BUILD_DIR=D:\ncaa14\ncaa14-nx\app\out\switch-pgo-use"
set "CMAKE_EXTRA=-DBANJO_PGO=use -DBANJO_SWITCH_LTO=ON"
call D:\ncaa14\ncaa14-nx\tools\build_switch.bat
