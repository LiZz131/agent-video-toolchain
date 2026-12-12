@echo off
rem Open Claude Code in the style-lab workspace (CLAUDE.md there holds the task brief)
call "%~dp0env.cmd"
cd /d "%AV%\style-lab"
claude %*
