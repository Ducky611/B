import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
ROBLOSECURITY = os.getenv("ROBLOSECURITY")
RBXEVENTTRACKER = os.getenv("RBXEVENTTRACKER")
PREFIX = "!"
PAUSE_INTERVAL = 57600
REQUIRED_ROLE = "OnDuty"
MANAGEMENT_ROLE = "Management"  

CATEGORY_ACTIVE = "「⛲」Fountain I"
CATEGORY_PAUSED = "「⏸️」Paused Timers"
CATEGORY_COMPLETED = "「✅」Completed Timers"
CHANNEL_PREFIX = "!s1"
CHANNEL_PREFIXES = ["!s1", "!s2", "!s3"]

TIMER_FILE = "data/timers.json"
NOTES_FILE = "data/notes.json"
HISTORY_FILE = "data/history.json"
SERVER_TIMER_FILE = "data/server_timers.json"
