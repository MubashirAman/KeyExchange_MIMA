@echo off
cd /d "%~dp0"
if exist ".run\serving-*" del /q ".run\serving-*"
