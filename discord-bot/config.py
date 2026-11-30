import os
import sys
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

def get_env_str(key: str, default: str = "") -> str:
    val = os.getenv(key, default).strip()
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        val = val[1:-1].strip()
    return val

def get_env_int(key: str, default: int = 0) -> int:
    val = os.getenv(key, "").strip()
    try:
        return int(val) if val else default
    except ValueError:
        return default

def get_env_bool(key: str, default: bool = False) -> bool:
    val = os.getenv(key, "").strip().lower()
    if val in ("true", "1", "yes", "on"):
        return True
    if val in ("false", "0", "no", "off"):
        return False
    return default

def get_optional_int(key: str) -> int | None:
    val = os.getenv(key, "").strip()
    try:
        return int(val) if val else None
    except ValueError:
        return None

DISCORD_TOKEN = get_env_str("DISCORD_TOKEN")
GUILD_ID = get_env_int("GUILD_ID")

CATEGORY_APP_ID = get_env_int("CATEGORY_APP_ID")
CATEGORY_SUPPORT_ID = get_env_int("CATEGORY_SUPPORT_ID")
CATEGORY_TERROR_ID = get_env_int("CATEGORY_TERROR_ID")

ROLE_APP_PING_ID = get_env_int("ROLE_APP_PING_ID")
ROLE_SUPPORT_PING_ID = get_env_int("ROLE_SUPPORT_PING_ID")
ROLE_TERROR_PING_ID = get_env_int("ROLE_TERROR_PING_ID")
ROLE_WHITELIST_ID = get_optional_int("ROLE_WHITELIST_ID")
ROLE_REMOVE_ID = get_optional_int("ROLE_REMOVE_ID") or get_optional_int("ROLE_REMOVE_ON_ACCEPT_ID")

SUPABASE_URL = get_env_str("SUPABASE_URL")
SUPABASE_KEY = get_env_str("SUPABASE_KEY")
SUPABASE_TABLE = get_env_str("SUPABASE_TABLE", "whitelist")

GEMINI_API_KEY = get_env_str("GEMINI_API_KEY")
AI_AUTO_REJECT_FAILED = get_env_bool("AI_AUTO_REJECT_FAILED", False)
AI_MODEL_NAME = get_env_str("AI_MODEL_NAME", "gemini-flash-latest")

ENABLE_LOGS = get_env_bool("ENABLE_LOGS", True)
LOG_CHANNEL_ID = get_optional_int("LOG_CHANNEL_ID")
DELETED_LOG_CHANNEL_ID = get_optional_int("DELETED_LOG_CHANNEL_ID")

DB_PATH = Path(__file__).parent / "tickets.db"

def validate_config():
    missing = []
    if not DISCORD_TOKEN:
        missing.append("DISCORD_TOKEN")
    if not GUILD_ID:
        missing.append("GUILD_ID")
    if not CATEGORY_APP_ID:
        missing.append("CATEGORY_APP_ID")
    if not CATEGORY_SUPPORT_ID:
        missing.append("CATEGORY_SUPPORT_ID")
    if not CATEGORY_TERROR_ID:
        missing.append("CATEGORY_TERROR_ID")
    if not ROLE_APP_PING_ID:
        missing.append("ROLE_APP_PING_ID")
    if not ROLE_SUPPORT_PING_ID:
        missing.append("ROLE_SUPPORT_PING_ID")
    if not ROLE_TERROR_PING_ID:
        missing.append("ROLE_TERROR_PING_ID")

    if missing:
        print("=" * 60, file=sys.stderr)
        print("ВНИМАНИЕ! В файле .env не заполнены следующие параметры:", file=sys.stderr)
        for item in missing:
            print(f" - {item}", file=sys.stderr)
        print("Бот может работать некорректно. Заполните .env на основе .env.example", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
