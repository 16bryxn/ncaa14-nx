@echo off
rem The PGO training NRO (instrumented, copies in place, no LTO: GCC instruments before its inliner, app/CMakeLists.txt).
setlocal
set "JOBS=2"
set "IN_PLACE=ON"
set "GUARD_FORMS=OFF"
set "BUILD_DIR=D:\ncaa14\ncaa14-nx\app\out\switch-pgo-gen"
set "CMAKE_EXTRA=-DBANJO_PGO=generate"
call D:\ncaa14\ncaa14-nx\tools\build_switch.bat
