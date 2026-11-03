"""
JARVIS plugin — Google Calendar.

"Ana, o que tenho hoje?", "minha agenda da semana", "marca dentista sexta às
15h". Reads and creates events on the user's primary calendar.

SETUP (once):
  1. console.cloud.google.com → create a project → enable "Google Calendar API".
  2. Credentials → OAuth client ID → type "Desktop app" → download the JSON.
  3. ⚙ Plugin Settings → "Google Agenda" → paste the path of that file.
  The first request opens the browser to authorise; the token is saved as
  config/token_calendar.json (git-ignored) and refreshed on its own afterwards.
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

from core import outcome
from memory.config_manager import get_plugin_config

_NS = "google_calendar"
_SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


TOKEN_FILE = _base_dir() / "config" / "token_calendar.json"


def _service():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), _SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            secret = (get_plugin_config(_NS).get("client_secret_path") or "").strip().strip('"')
            if not secret or not Path(secret).exists():
                raise RuntimeError("the OAuth client file is not set — see Plugin Settings > Google Agenda")
            creds = InstalledAppFlow.from_client_secrets_file(secret, _SCOPES).run_local_server(port=0)
        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


def _local_tz():
    return datetime.now().astimezone().tzinfo


def _fmt(ev: dict) -> str:
    start = ev.get("start", {})
    when = start.get("dateTime") or start.get("date") or ""
    try:
        if "T" in when:
            dt = datetime.fromisoformat(when)
            when = dt.strftime("%a %d/%m %H:%M")
        else:
            when = datetime.fromisoformat(when).strftime("%a %d/%m (dia todo)")
    except ValueError:
        pass
    return f"{when} — {ev.get('summary', '(sem título)')}"


def run(parameters: dict, player=None) -> str:
    p = parameters or {}
    action = (p.get("action") or "upcoming").strip().lower()
    try:
        svc = _service()
    except ImportError as e:
        return outcome.failed("google_calendar", f"missing package: {e.name}")
    except Exception as e:
        return outcome.failed("google_calendar", str(e))

    tz = _local_tz()
    now = datetime.now(tz)
    try:
        if action in ("upcoming", "today", "week"):
            days = {"today": 0, "week": 7}.get(action, int(p.get("days") or 3))
            end = (now.replace(hour=23, minute=59) + timedelta(days=days))
            start = now.replace(hour=0, minute=0, second=0) if action == "today" else now
            evs = svc.events().list(calendarId="primary", timeMin=start.isoformat(),
                                    timeMax=end.isoformat(), singleEvents=True,
                                    orderBy="startTime", maxResults=25).execute().get("items", [])
            lines = [_fmt(e) for e in evs]
            if player and hasattr(player, "show_content") and lines:
                try:
                    player.show_content("AGENDA", "\n".join(lines))
                except Exception:
                    pass
            return outcome.done("google_calendar", events="; ".join(lines) or "nothing scheduled")

        if action == "add":
            title = (p.get("title") or "").strip()
            when = (p.get("start") or "").strip()
            if not title or not when:
                return outcome.ask("google_calendar", "Qual o nome do compromisso e quando?")
            try:
                st = datetime.fromisoformat(when.replace(" ", "T"))
            except ValueError:
                return outcome.failed("google_calendar", "start must be YYYY-MM-DD HH:MM")
            if st.tzinfo is None:
                st = st.replace(tzinfo=tz)
            dur = int(p.get("duration_minutes") or 60)
            body = {"summary": title,
                    "start": {"dateTime": st.isoformat()},
                    "end": {"dateTime": (st + timedelta(minutes=dur)).isoformat()}}
            if p.get("description"):
                body["description"] = p["description"]
            ev = svc.events().insert(calendarId="primary", body=body).execute()
            return outcome.done("google_calendar", created=_fmt(ev), link=ev.get("htmlLink", ""))
    except Exception as e:
        return outcome.failed("google_calendar", f"Google Calendar error: {e}")

    return outcome.failed("google_calendar", "action must be today, week, upcoming or add")


PLUGIN = {
    "name": "google_calendar",
    "description": (
        "The user's Google Calendar. action='today' ('o que tenho hoje?'), 'week' "
        "('minha agenda da semana'), 'upcoming' with days; 'add' with title, start "
        "'YYYY-MM-DD HH:MM' and optional duration_minutes/description ('marca "
        "dentista sexta às 15h'). Resolve relative dates against the current date first."
    ),
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "action":           {"type": "STRING", "description": "today | week | upcoming | add"},
            "days":             {"type": "INTEGER", "description": "upcoming: how many days ahead"},
            "title":            {"type": "STRING"},
            "start":            {"type": "STRING", "description": "add: YYYY-MM-DD HH:MM"},
            "duration_minutes": {"type": "INTEGER"},
            "description":      {"type": "STRING"},
        },
        "required": ["action"],
    },
    "tier": "extra",
}

PLUGIN_SETTINGS = {
    "namespace": _NS,
    "title": "Google Agenda",
    "fields": [
        {"key": "client_secret_path", "label": "Arquivo OAuth (client_secret….json)",
         "type": "text", "placeholder": r"C:\Users\…\Downloads\client_secret_xxx.json"},
    ],
}
