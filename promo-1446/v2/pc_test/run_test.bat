@echo off
setlocal
cd /d "%~dp0"
set "B="
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender *") do if exist "%%D\blender.exe" set "B=%%D\blender.exe"
if not defined B (
  echo Blender was not found in Program Files. Please install it from blender.org
  pause
  exit /b 1
)
echo Using "%B%"
"%B%" --background "%~dp0street_test.blend" --python "%~dp0gpu_test.py"
echo.
if exist result.txt type result.txt
pause
