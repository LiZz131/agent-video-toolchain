@echo off
rem Open Claude Code inside OpenMontage with the venv active and all temp/cache on F:
call "%~dp0env.cmd"
cd /d "%AV%\OpenMontage"
call ".venv\Scripts\activate.bat"
claude %*
