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

DATA_DIR = os.getenv("DATA_DIR", "data")
TIMER_FILE = f"{DATA_DIR}/timers.json"
NOTES_FILE = f"{DATA_DIR}/notes.json"
HISTORY_FILE = f"{DATA_DIR}/history.json"
SERVER_TIMER_FILE = f"{DATA_DIR}/server_timers.json"
