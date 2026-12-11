@echo off
rem Starts the Farm Merge Valley bot (farm-merge-valet) from source.
cd /d "%~dp0"
uv run --locked farm-merge-valet
