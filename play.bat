@echo off
rem Finds Godot 4.7: the GODOT variable, then godot_path.txt next to this file, then PATH
if "%GODOT%"=="" if exist "%~dp0godot_path.txt" set /p GODOT=<"%~dp0godot_path.txt"
if "%GODOT%"=="" for %%G in (godot.exe) do set "GODOT=%%~$PATH:G"
if "%GODOT%"=="" goto missing
if not exist "%GODOT%" goto missing
if not exist "%~dp0.godot\imported" "%GODOT%" --headless --path "%~dp0." --import
start "" "%GODOT%" --path "%~dp0."
exit /b 0
:missing
echo Godot 4.7 not found. Write the full path of your Godot exe into godot_path.txt next to this file.
pause
exit /b 1
