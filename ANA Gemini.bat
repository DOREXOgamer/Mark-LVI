@echo off
rem ANA Gemini: the conversation runs on Google's Gemini Live, as before.
rem ANA starts in the LOCAL profile by default (Locally Uncensored + Whisper +
rem Windows voices); this launcher picks the Gemini setup in config\api_keys.json.
cd /d "%~dp0"
set ANA_PROFILE=gemini
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "ANA Gemini" pythonw main.py
) else (
    python main.py
)
