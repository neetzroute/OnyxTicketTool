import aiohttp
import asyncio
import logging
from datetime import datetime
from typing import Tuple, Optional, Dict, Any
from config import SUPABASE_URL, SUPABASE_KEY, SUPABASE_TABLE

logger = logging.getLogger("OnyxBot.Supabase")

def _get_base_url() -> str:
    if not SUPABASE_URL:
        return ""
    return SUPABASE_URL[:-1] if SUPABASE_URL.endswith("/") else SUPABASE_URL

def _get_headers() -> Dict[str, str]:
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

def is_configured() -> bool:
    return bool(SUPABASE_URL and SUPABASE_KEY and "your-project" not in SUPABASE_URL)

async def add_to_whitelist(discord_id: str, nickname: str) -> Tuple[bool, str]:
    if not is_configured():
        logger.warning("Supabase не настроен в .env!")
        return False, "⚠️ База данных Supabase не настроена в конфигурации бота (.env)!"

    base_url = _get_base_url()
    endpoint = f"{base_url}/rest/v1/{SUPABASE_TABLE}"
    headers = _get_headers()
    headers["Prefer"] = "resolution=merge-duplicates"

    payload = {
        "discord_id": str(discord_id),
        "nickname": nickname,
        "is_active": True,
        "updated_at": datetime.utcnow().isoformat()
    }

    try:
        timeout = aiohttp.ClientTimeout(total=8.0)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(endpoint, json=payload, headers=headers) as resp:
                if resp.status in (200, 201, 204):
                    logger.info(f"Игрок {nickname} ({discord_id}) успешно добавлен в Supabase.")
                    return True, f"✅ Игрок **{nickname}** успешно внесен в белый список Supabase."
                else:
                    try:
                        err_json = await resp.json()
                        err_msg = err_json.get("message") or err_json.get("hint") or str(err_json)
                    except Exception:
                        err_msg = await resp.text()
                    logger.error(f"Ошибка добавления в Supabase (HTTP {resp.status}): {err_msg}")
                    return False, f"❌ Ошибка базы данных Supabase ({resp.status}): {err_msg}"
    except Exception as e:
        logger.exception(f"Исключение при запросе к Supabase: {e}")
        return False, f"⚠️ Не удалось подключиться к Supabase: {e}"

async def deactivate_whitelist(discord_id: str) -> Tuple[bool, str]:
    if not is_configured():
        return False, "Supabase не настроен."

    base_url = _get_base_url()
    endpoint = f"{base_url}/rest/v1/{SUPABASE_TABLE}?discord_id=eq.{discord_id}"
    headers = _get_headers()

    payload = {
        "is_active": False,
        "updated_at": datetime.utcnow().isoformat()
    }

    try:
        timeout = aiohttp.ClientTimeout(total=8.0)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.patch(endpoint, json=payload, headers=headers) as resp:
                if resp.status in (200, 204):
                    logger.info(f"Вайтлист для Discord ID {discord_id} деактивирован в Supabase.")
                    return True, "✅ Доступ в вайтлисте успешно деактивирован."
                else:
                    err = await resp.text()
                    logger.error(f"Ошибка деактивации в Supabase: {err}")
                    return False, f"Ошибка Supabase {resp.status}"
    except Exception as e:
        logger.error(f"Исключение при деактивации в Supabase: {e}")
        return False, str(e)

async def activate_whitelist(discord_id: str) -> Tuple[bool, str]:
    if not is_configured():
        return False, "Supabase не настроен."

    base_url = _get_base_url()
    endpoint = f"{base_url}/rest/v1/{SUPABASE_TABLE}?discord_id=eq.{discord_id}"
    headers = _get_headers()

    payload = {
        "is_active": True,
        "updated_at": datetime.utcnow().isoformat()
    }

    try:
        timeout = aiohttp.ClientTimeout(total=8.0)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.patch(endpoint, json=payload, headers=headers) as resp:
                if resp.status in (200, 204):
                    logger.info(f"Вайтлист для Discord ID {discord_id} активирован в Supabase.")
                    return True, "✅ Доступ в вайтлисте успешно активирован."
                else:
                    err = await resp.text()
                    logger.error(f"Ошибка активации в Supabase: {err}")
                    return False, f"Ошибка Supabase {resp.status}"
    except Exception as e:
        logger.error(f"Исключение при активации в Supabase: {e}")
        return False, str(e)

async def get_player_by_discord_id(discord_id: str) -> Optional[Dict[str, Any]]:
    if not is_configured():
        return None

    base_url = _get_base_url()
    endpoint = f"{base_url}/rest/v1/{SUPABASE_TABLE}?discord_id=eq.{discord_id}&select=*&limit=1"
    headers = _get_headers()

    try:
        timeout = aiohttp.ClientTimeout(total=5.0)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(endpoint, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if isinstance(data, list) and len(data) > 0:
                        return data[0]
                return None
    except Exception as e:
        logger.error(f"Ошибка получения игрока из Supabase: {e}")
        return None

async def get_player_by_nickname(nickname: str) -> Optional[Dict[str, Any]]:
    if not is_configured():
        return None

    base_url = _get_base_url()
    endpoint = f"{base_url}/rest/v1/{SUPABASE_TABLE}?nickname=ilike.{nickname}&select=*&limit=1"
    headers = _get_headers()

    try:
        timeout = aiohttp.ClientTimeout(total=5.0)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(endpoint, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if isinstance(data, list) and len(data) > 0:
                        return data[0]
                return None
    except Exception as e:
        logger.error(f"Ошибка поиска ника в Supabase: {e}")
        return None
