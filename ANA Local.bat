@echo off
rem ANA Local: everything on this computer (Locally Uncensored + Whisper + Windows voices).
rem This is now the DEFAULT (a plain start does the same); kept so the choice is
rem explicit. Engine settings live in config\profile_local.json; "ANA Gemini.bat"
rem starts the Gemini setup instead.
cd /d "%~dp0"
set ANA_PROFILE=local
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "ANA Local" pythonw main.py
) else (
    python main.py
)
