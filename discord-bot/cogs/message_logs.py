import io
import logging
from datetime import datetime
import discord
from discord.ext import commands

import config

logger = logging.getLogger("OnyxBot.MessageLogs")

COLOR_DELETE = 0xED4245
COLOR_BULK_DELETE = 0xE67E22


class MessageLogs(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def get_target_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        target_id = config.DELETED_LOG_CHANNEL_ID or config.LOG_CHANNEL_ID
        if not target_id:
            return None
        ch = guild.get_channel(target_id)
        return ch if isinstance(ch, discord.TextChannel) else None

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        log_channel = self.get_target_log_channel(message.guild)
        if not log_channel:
            return

        if message.channel.id == log_channel.id:
            return

        content = message.clean_content or message.content or ""
        attachment_lines = []
        first_image_url = None

        for att in message.attachments:
            size_kb = att.size / 1024
            size_str = f"{size_kb:.1f} KB" if size_kb < 1024 else f"{size_kb / 1024:.2f} MB"
            attachment_lines.append(f"• [`{att.filename}`]({att.url}) ({size_str})")

            if not first_image_url and att.content_type and att.content_type.startswith("image/"):
                first_image_url = att.proxy_url or att.url

        sticker_lines = [f"• Стикер: **{s.name}**" for s in message.stickers]

        if not content and not attachment_lines and not sticker_lines:
            content = "*[Текст сообщения не сохранился в кэше или сообщение было системным]*"

        embed = discord.Embed(
            title="🗑️ Сообщение удалено",
            color=COLOR_DELETE,
            timestamp=discord.utils.utcnow()
        )

        embed.set_author(
            name=f"{message.author.display_name} ({message.author})",
            icon_url=message.author.display_avatar.url
        )

        if content:
            display_text = content if len(content) <= 3800 else content[:3800] + "... *(обрезано)*"
            embed.description = f"**Содержимое:**\n>>> {display_text}"

        created_epoch = int(message.created_at.timestamp())
        now_epoch = int(datetime.utcnow().timestamp())

        embed.add_field(name="👤 Автор", value=message.author.mention, inline=True)
        embed.add_field(name="📍 Канал", value=message.channel.mention, inline=True)
        embed.add_field(name="🆔 ID автора", value=f"`{message.author.id}`", inline=True)

        embed.add_field(
            name="🕒 Отправлено",
            value=f"<t:{created_epoch}:T> (<t:{created_epoch}:R>)",
            inline=True
        )
        embed.add_field(
            name="🗑️ Удалено",
            value=f"<t:{now_epoch}:T>",
            inline=True
        )
        embed.add_field(name="\u200b", value="\u200b", inline=True)

        if attachment_lines:
            embed.add_field(
                name=f"📎 Вложения ({len(message.attachments)})",
                value="\n".join(attachment_lines)[:1024],
                inline=False
            )

        if sticker_lines:
            embed.add_field(
                name="🎨 Стикеры",
                value="\n".join(sticker_lines)[:1024],
                inline=False
            )

        if first_image_url:
            embed.set_image(url=first_image_url)

        embed.set_footer(text=f"ID сообщения: {message.id} • Onyx Message Audit")

        try:
            await log_channel.send(embed=embed)
        except discord.HTTPException as e:
            logger.error(f"Не удалось отправить лог удаления сообщения: {e}")

    @commands.Cog.listener()
    async def on_bulk_message_delete(self, messages: list[discord.Message]):
        if not messages:
            return

        guild = messages[0].guild
        if not guild:
            return

        log_channel = self.get_target_log_channel(guild)
        if not log_channel:
            return

        channel = messages[0].channel
        if channel.id == log_channel.id:
            return

        lines = [
            f"=== МАССОВОЕ УДАЛЕНИЕ: #{channel.name} ===",
            f"Всего удалено: {len(messages)} сообщений",
            f"Время: {datetime.utcnow().strftime('%d.%m.%Y %H:%M:%S UTC')}",
            "=" * 50,
            ""
        ]

        for msg in reversed(messages):
            timestamp = msg.created_at.strftime("%d.%m.%Y %H:%M:%S")
            author = f"{msg.author} ({msg.author.id})"
            text = msg.clean_content or "[Вложения / Системное]"
            lines.append(f"[{timestamp}] {author}: {text}")

        txt_content = "\r\n".join(lines)
        file_bytes = io.BytesIO(txt_content.encode("utf-8-sig"))
        log_file = discord.File(file_bytes, filename=f"bulk-delete-{channel.name}.txt")

        embed = discord.Embed(
            title="🧹 Массовое удаление сообщений",
            description=f"В канале {channel.mention} было одновременно удалено **{len(messages)}** сообщений.",
            color=COLOR_BULK_DELETE,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="📍 Канал", value=channel.mention, inline=True)
        embed.add_field(name="🔢 Количество", value=str(len(messages)), inline=True)
        embed.set_footer(text=f"ID канала: {channel.id} • Onyx Message Audit")

        try:
            await log_channel.send(embed=embed, file=log_file)
        except discord.HTTPException as e:
            logger.error(f"Не удалось отправить лог массового удаления: {e}")


async def setup(bot: commands.Bot):
    await bot.add_cog(MessageLogs(bot))
