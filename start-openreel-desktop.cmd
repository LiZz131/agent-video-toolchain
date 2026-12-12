@echo off
rem Launch the OpenReel desktop app (needed for MCP). Rebuild after `git pull`:
rem   set OPENREEL_DESKTOP=1 && pnpm --filter @openreel/web build && cd apps\desktop && pnpm run build:main
call "%~dp0env.cmd"
cd /d "%AV%\openreel-video\apps\desktop"
pnpm start
