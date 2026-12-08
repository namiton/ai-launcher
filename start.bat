@echo off
cd /d "%~dp0"
py -3 -I launcher.py serve --open %*
