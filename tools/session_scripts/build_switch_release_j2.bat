@echo off
rem The release NRO: PGO use (pgo-inplace\) and LTO, copies in place, no guard forms, no game shader built in
rem (BANJO_RENUT_RELEASE_SHADERS: the empty table of tools/renut_release_shaders.py --empty-table).
setlocal
set "JOBS=2"
set "IN_PLACE=ON"
set "GUARD_FORMS=OFF"
set "BUILD_DIR=D:\ncaa14\ncaa14-nx\app\out\switch-release"
set "CMAKE_EXTRA=-DBANJO_PGO=use -DBANJO_SWITCH_LTO=ON -DBANJO_RENUT_RELEASE_SHADERS=ON"
echo JOBS=%JOBS% IN_PLACE=%IN_PLACE% GUARD_FORMS=%GUARD_FORMS% BUILD_DIR=%BUILD_DIR% CMAKE_EXTRA=%CMAKE_EXTRA%
call D:\ncaa14\ncaa14-nx\tools\build_switch.bat
