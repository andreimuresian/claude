@echo off
REM Builds the RF chain touchstones with the settings in rf_chain_config.json (same folder).
REM Double-click, or drag another .json configuration onto this file.
cd /d "%~dp0"
if "%~1"=="" (python rf_chain.py rf_chain_config.json) else (python rf_chain.py "%~1")
pause
