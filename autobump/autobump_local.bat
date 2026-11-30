@echo off
chcp 65001 >nul
title FunPay Auto-Bump 24/7
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0autobump_local.ps1" -Loop
pause
