@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set VO_EX_EDITION_TEST=1
echo OEM / Japanese original / PowerVR single-display trial
echo Select XInput for expanded F7. Check the resolution option to apply the chosen aspect.
echo PowerVR supports only options 1 and 2. Its wide mode uses 1024x576.
choice /c 1234 /m "1 Native, 2 16:9, 3 21:9, 4 32:9"
if errorlevel 5 exit /b 1
if errorlevel 1 set VO_EX_TEST_ASPECT=4:3
if errorlevel 2 set VO_EX_TEST_ASPECT=16:9
if errorlevel 3 set VO_EX_TEST_ASPECT=21:9
if errorlevel 4 set VO_EX_TEST_ASPECT=32:9
start "" "v-on-patcher.exe"
