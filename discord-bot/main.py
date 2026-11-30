import asyncio
import logging
import discord
from discord.ext import commands

import config
import database
from views.tickets import MainMenuTicketView, AppTicketView, StandardTicketView

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)-7s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("OnyxBot")


class OnyxTicketBot(commands.Bot):
    def __init__(self, intents: discord.Intents):
        super().__init__(
            command_prefix="!",
            intents=intents,
            help_command=None
        )

    async def setup_hook(self):
        logger.info("Инициализация базы данных SQLite...")
        await database.init_db()

        logger.info("Регистрация постоянных интерфейсов (Persistent Views)...")
        self.add_view(MainMenuTicketView())
        self.add_view(AppTicketView())
        self.add_view(StandardTicketView())

        logger.info("Загрузка расширения cogs.tickets...")
        await self.load_extension("cogs.tickets")
        logger.info("Загрузка расширения cogs.message_logs...")
        await self.load_extension("cogs.message_logs")
        logger.info("Загрузка расширения cogs.whitelist_sync...")
        await self.load_extension("cogs.whitelist_sync")

        if config.GUILD_ID:
            guild_obj = discord.Object(id=config.GUILD_ID)
            self.tree.copy_global_to(guild=guild_obj)
            synced = await self.tree.sync(guild=guild_obj)
            logger.info(f"Синхронизировано {len(synced)} слэш-команд для гильдии {config.GUILD_ID}")
        else:
            synced = await self.tree.sync()
            logger.info(f"Синхронизировано {len(synced)} глобальных слэш-команд")

    async def on_ready(self):
        logger.info("=" * 60)
        logger.info(f"Бот успешно авторизован как: {self.user} (ID: {self.user.id})")
        logger.info(f"Подключено серверов: {len(self.guilds)}")
        logger.info(f"Supabase Whitelist: {'ПОДКЛЮЧЕН (' + config.SUPABASE_URL + ')' if config.SUPABASE_URL else 'НЕ НАСТРОЕН'}")
        logger.info(f"ИИ-проверка заявок (Gemini): {'АКТИВНА (' + config.AI_MODEL_NAME + ')' if config.GEMINI_API_KEY else 'ВЫКЛЮЧЕНА (нет GEMINI_API_KEY)'}")
        del_log_target = config.DELETED_LOG_CHANNEL_ID or config.LOG_CHANNEL_ID
        logger.info(f"Система логов тикетов: {'ВКЛЮЧЕНА (Канал: ' + str(config.LOG_CHANNEL_ID) + ')' if config.ENABLE_LOGS else 'ОТКЛЮЧЕНА'}")
        logger.info(f"Логи удалений сообщений: {'ВКЛЮЧЕНЫ (Канал: ' + str(del_log_target) + ')' if del_log_target else 'ОТКЛЮЧЕНЫ'}")
        logger.info("=" * 60)

        activity = discord.Activity(
            type=discord.ActivityType.playing,
            name="Onyx - лучший сервер СНГ"
        )
        await self.change_presence(status=discord.Status.online, activity=activity)


def run_bot(intents: discord.Intents):
    bot = OnyxTicketBot(intents=intents)
    bot.run(config.DISCORD_TOKEN)


def main():
    config.validate_config()
    if not config.DISCORD_TOKEN:
        logger.critical("Не указан DISCORD_TOKEN в файле .env! Запуск невозможен.")
        return

    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True
    intents.guilds = True

    try:
        run_bot(intents)
    except discord.errors.PrivilegedIntentsRequired:
        logger.warning("=" * 65)
        logger.warning("⚠️ Привилегированные интенты не включены в Discord Developer Portal.")
        logger.warning("⚙️ Бот автоматически переключается в базовый режим (Intents.default())...")
        logger.warning("=" * 65)
        default_intents = discord.Intents.default()
        run_bot(default_intents)


if __name__ == "__main__":
    main()
