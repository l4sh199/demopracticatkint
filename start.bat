@echo off
setlocal
cd /d "%~dp0"
set "TCL_LIBRARY=%~dp0runtime\tcl\tcl8.6"
set "TK_LIBRARY=%~dp0runtime\tcl\tk8.6"
runtime\python.exe -B main.py
if errorlevel 1 pause
