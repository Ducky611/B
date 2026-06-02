import json
import os

def _load(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r") as f:
            return json.load(f)
    except Exception:
        return default

def _save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)

from config import TIMER_FILE, NOTES_FILE, HISTORY_FILE, SERVER_TIMER_FILE

timers = _load(TIMER_FILE, {})
notes = _load(NOTES_FILE, {})
history = _load(HISTORY_FILE, {})
server_timers = _load(SERVER_TIMER_FILE, {"s1": None, "s2": None})

def save_timers():
    _save(TIMER_FILE, timers)

def save_notes():
    _save(NOTES_FILE, notes)

def save_history():
    _save(HISTORY_FILE, history)

def save_server_timers():
    _save(SERVER_TIMER_FILE, server_timers)
