import aiosqlite
import time
from datetime import datetime
from typing import Optional, Dict, Any
from config import DB_PATH

async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                channel_id INTEGER PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                ticket_type TEXT NOT NULL,
                minecraft_nick TEXT,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                closed_at TIMESTAMP,
                closed_by INTEGER,
                app_data TEXT
            )
        """)
        try:
            await db.execute("ALTER TABLE tickets ADD COLUMN app_data TEXT")
        except Exception:
            pass
        await db.execute("""
            CREATE TABLE IF NOT EXISTS rejected_users (
                user_id INTEGER PRIMARY KEY,
                rejected_at INTEGER NOT NULL,
                reason TEXT
            )
        """)
        await db.commit()

async def create_ticket(
    channel_id: int,
    guild_id: int,
    user_id: int,
    ticket_type: str,
    minecraft_nick: Optional[str] = None,
    app_data: Optional[str] = None
) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO tickets (channel_id, guild_id, user_id, ticket_type, minecraft_nick, status, created_at, app_data)
            VALUES (?, ?, ?, ?, ?, 'open', ?, ?)
        """, (channel_id, guild_id, user_id, ticket_type, minecraft_nick, datetime.utcnow(), app_data))
        await db.commit()

async def get_ticket(channel_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM tickets WHERE channel_id = ?",
            (channel_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

async def get_open_ticket(user_id: int, ticket_type: str) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT * FROM tickets 
            WHERE user_id = ? AND ticket_type = ? AND status = 'open'
            ORDER BY created_at DESC LIMIT 1
        """, (user_id, ticket_type)) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

async def set_ticket_status(channel_id: int, status: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE tickets SET status = ? WHERE channel_id = ?",
            (status, channel_id)
        )
        await db.commit()

async def close_ticket(channel_id: int, closed_by: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE tickets 
            SET status = 'closed', closed_at = ?, closed_by = ? 
            WHERE channel_id = ?
        """, (datetime.utcnow(), closed_by, channel_id))
        await db.commit()

async def add_rejected_user(user_id: int, reason: str = "") -> None:
    now_epoch = int(time.time())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT OR REPLACE INTO rejected_users (user_id, rejected_at, reason)
            VALUES (?, ?, ?)
        """, (user_id, now_epoch, reason))
        await db.commit()

async def get_rejected_user(user_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM rejected_users WHERE user_id = ?",
            (user_id,)
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return dict(row)
            return None

async def remove_rejected_user(user_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM rejected_users WHERE user_id = ?", (user_id,))
        await db.commit()
