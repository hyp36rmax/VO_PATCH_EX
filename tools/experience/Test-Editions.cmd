@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "VO_EX_EDITION_TEST=1"
set "VO_EX_TEST_ASPECT="
echo Select XInput in the patcher for expanded F7 profiles.
choice /c 12 /m "1 Controllers only (including PowerVR), 2 OEM or Japanese original display trial"
if errorlevel 3 exit /b 1
if not errorlevel 1 exit /b 1
if not errorlevel 2 goto launch
echo Enable the resolution option in the patcher. PowerVR ignores these choices.
choice /c 1234 /m "1 Native, 2 16:9, 3 21:9, 4 32:9"
if errorlevel 5 exit /b 1
if not errorlevel 1 exit /b 1
if errorlevel 1 set VO_EX_TEST_ASPECT=4:3
if errorlevel 2 set VO_EX_TEST_ASPECT=16:9
if errorlevel 3 set VO_EX_TEST_ASPECT=21:9
if errorlevel 4 set VO_EX_TEST_ASPECT=32:9
:launch
start "" "v-on-patcher.exe"
