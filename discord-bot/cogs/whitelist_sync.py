import logging
import discord
from discord.ext import commands

import config
import texts
import supabase_client

logger = logging.getLogger("OnyxBot.WhitelistSync")

COLOR_REVOKE = 0xED4245
COLOR_SUSPEND = 0xE67E22
COLOR_RESTORE = 0x57F287


class WhitelistSync(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def get_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        if not config.ENABLE_LOGS or not config.LOG_CHANNEL_ID:
            return None
        ch = guild.get_channel(config.LOG_CHANNEL_ID)
        return ch if isinstance(ch, discord.TextChannel) else None

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if member.bot:
            return

        record = await supabase_client.get_player_by_discord_id(str(member.id))
        if not record:
            return

        if record.get("is_active", False):
            success, msg = await supabase_client.deactivate_whitelist(str(member.id))
            nickname = record.get("nickname", "Неизвестно")

            logger.info(f"Игрок {member} ({member.id}) покинул Discord. Вайтлист для ника {nickname} отозван.")

            log_channel = self.get_log_channel(member.guild)
            if log_channel:
                embed = discord.Embed(
                    title="🚨 Вайтлист отозван (Выход с сервера)",
                    description=(
                        f"Пользователь покинул Discord-сервер (или был исключен/забанен).\n"
                        f"Его игровой никнейм автоматически исключен из белого списка сервера Minecraft."
                    ),
                    color=COLOR_REVOKE,
                    timestamp=discord.utils.utcnow()
                )
                embed.set_author(
                    name=f"{member.display_name} ({member})",
                    icon_url=member.display_avatar.url
                )
                embed.add_field(name="👤 Discord аккаунт", value=f"{member.mention} (`{member}`)", inline=True)
                embed.add_field(name="🎮 Minecraft ник", value=f"`{nickname}`", inline=True)
                embed.add_field(name="🆔 ID пользователя", value=f"`{member.id}`", inline=True)
                embed.add_field(name="📡 Статус в Supabase", value="`is_active = false` (Вайтлист заблокирован)", inline=False)
                embed.set_footer(text="Onyx Whitelist Security")

                try:
                    await log_channel.send(embed=embed)
                except discord.HTTPException as e:
                    logger.error(f"Не удалось отправить аудит-лог отзыва вайтлиста: {e}")

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if after.bot or not config.ROLE_WHITELIST_ID:
            return

        had_role = any(r.id == config.ROLE_WHITELIST_ID for r in before.roles)
        has_role = any(r.id == config.ROLE_WHITELIST_ID for r in after.roles)

        if had_role == has_role:
            return

        record = await supabase_client.get_player_by_discord_id(str(after.id))
        if not record:
            return

        nickname = record.get("nickname", "Неизвестно")
        log_channel = self.get_log_channel(after.guild)

        if had_role and not has_role:
            if record.get("is_active", False):
                await supabase_client.deactivate_whitelist(str(after.id))
                logger.info(f"С игрока {after} снята роль вайтлиста. Ник {nickname} заблокирован в Supabase.")

                if log_channel:
                    embed = discord.Embed(
                        title="⚠️ Вайтлист заблокирован (Снятие роли)",
                        description=(
                            f"С пользователя была снята роль участника вайтлиста.\n"
                            f"Доступ на сервер Minecraft для никнейма **{nickname}** временно заблокирован."
                        ),
                        color=COLOR_SUSPEND,
                        timestamp=discord.utils.utcnow()
                    )
                    embed.set_author(
                        name=f"{after.display_name} ({after})",
                        icon_url=after.display_avatar.url
                    )
                    embed.add_field(name="👤 Discord аккаунт", value=after.mention, inline=True)
                    embed.add_field(name="🎮 Minecraft ник", value=f"`{nickname}`", inline=True)
                    embed.add_field(name="📡 Статус в Supabase", value="`is_active = false` (Доступ приостановлен)", inline=False)
                    embed.set_footer(text="Onyx Whitelist Security")

                    try:
                        await log_channel.send(embed=embed)
                    except discord.HTTPException:
                        pass

        elif not had_role and has_role:
            if not record.get("is_active", True):
                await supabase_client.activate_whitelist(str(after.id))
                logger.info(f"Игроку {after} возвращена роль вайтлиста. Ник {nickname} активирован в Supabase.")

                if log_channel:
                    embed = discord.Embed(
                        title="✅ Вайтлист восстановлен (Выдача роли)",
                        description=(
                            f"Пользователю была назначена роль участника вайтлиста.\n"
                            f"Доступ на сервер Minecraft для никнейма **{nickname}** успешно восстановлен."
                        ),
                        color=COLOR_RESTORE,
                        timestamp=discord.utils.utcnow()
                    )
                    embed.set_author(
                        name=f"{after.display_name} ({after})",
                        icon_url=after.display_avatar.url
                    )
                    embed.add_field(name="👤 Discord аккаунт", value=after.mention, inline=True)
                    embed.add_field(name="🎮 Minecraft ник", value=f"`{nickname}`", inline=True)
                    embed.add_field(name="📡 Статус в Supabase", value="`is_active = true` (Доступ активен)", inline=False)
                    embed.set_footer(text="Onyx Whitelist Security")

                    try:
                        await log_channel.send(embed=embed)
                    except discord.HTTPException:
                        pass


async def setup(bot: commands.Bot):
    await bot.add_cog(WhitelistSync(bot))
