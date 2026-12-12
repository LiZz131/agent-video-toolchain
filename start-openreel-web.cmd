@echo off
rem OpenReel browser editor at http://localhost:5173
call "%~dp0env.cmd"
cd /d "%AV%\openreel-video"
pnpm dev
