import io
import re
import asyncio
import logging
from datetime import datetime
import discord
from discord.ext import commands
from discord import app_commands, ui

import config
import texts
import database
import supabase_client
import ai_reviewer
from views.tickets import (
    MainMenuTicketView,
    AppTicketView,
    StandardTicketView,
    CloseConfirmView
)

logger = logging.getLogger("OnyxBot.Tickets")

def clean_channel_name(prefix: str, username: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9а-яА-ЯёЁ_-]", "", username).lower()
    name = f"{prefix}-{cleaned}"
    return name[:32]

def format_datetime(dt_val) -> str:
    if isinstance(dt_val, str):
        try:
            dt = datetime.fromisoformat(dt_val)
            return dt.strftime("%d.%m.%Y %H:%M:%S")
        except ValueError:
            return dt_val
    elif isinstance(dt_val, datetime):
        return dt_val.strftime("%d.%m.%Y %H:%M:%S")
    return "Не указана"


class TicketManager(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.active_quizzes = {}

    @app_commands.command(
        name="setup-tickets",
        description="Отправить главное меню тикетов в текущий канал (только для Администраторов)"
    )
    @app_commands.default_permissions(administrator=True)
    async def setup_tickets_command(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("⛔ Команда доступна только администраторам сервера.", ephemeral=True)
            return

        embed = discord.Embed(
            title=texts.MAIN_PANEL_TITLE,
            description=texts.MAIN_PANEL_DESCRIPTION,
            color=texts.COLOR_PRIMARY
        )
        embed.set_footer(text=texts.MAIN_PANEL_FOOTER)
        if interaction.guild.icon:
            embed.set_thumbnail(url=interaction.guild.icon.url)

        view = MainMenuTicketView(self)
        await interaction.channel.send(embed=embed, view=view)
        await interaction.response.send_message("✅ Главное меню тикетов успешно опубликовано в канале!", ephemeral=True)

    async def create_app_channel(
        self,
        interaction: discord.Interaction,
        nickname: str,
        q1: str,
        q2: str,
        q3: str,
        q4: str
    ):
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        category = guild.get_channel(config.CATEGORY_APP_ID)
        if not isinstance(category, discord.CategoryChannel):
            await interaction.followup.send(
                "❌ Категория для заявок не найдена или не настроена (CATEGORY_APP_ID). Обратитесь к администратору.",
                ephemeral=True
            )
            return

        staff_role = guild.get_role(config.ROLE_APP_PING_ID)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False, view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                attach_files=True,
                embed_links=True
            ),
            guild.me: discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                manage_messages=True
            )
        }

        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                attach_files=True,
                embed_links=True,
                manage_messages=True
            )

        channel_name = clean_channel_name("заявка", interaction.user.name)

        try:
            channel = await category.create_text_channel(
                name=channel_name,
                overwrites=overwrites,
                topic=f"Заявка на сервер: {nickname} (Пользователь: {interaction.user})"
            )
        except discord.HTTPException as e:
            logger.error(f"Не удалось создать канал заявки: {e}")
            await interaction.followup.send("❌ Не удалось создать канал тикета. Проверьте права бота.", ephemeral=True)
            return

        await database.create_ticket(
            channel_id=channel.id,
            guild_id=guild.id,
            user_id=interaction.user.id,
            ticket_type="app",
            minecraft_nick=nickname
        )

        embed = discord.Embed(
            title=texts.APP_CHANNEL_EMBED_TITLE,
            description=texts.APP_CHANNEL_EMBED_DESC,
            color=texts.COLOR_PRIMARY,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🎮 Игровой никнейм", value=f"`{nickname}`", inline=True)
        embed.add_field(name="👤 Discord аккаунт", value=f"{interaction.user.mention} (`{interaction.user}`)", inline=True)
        embed.add_field(name="🆔 ID автора", value=f"`{interaction.user.id}`", inline=True)
        embed.add_field(name=f"📋 {texts.APP_FIELD_Q1_LABEL}", value=f"```\n{q1}\n```", inline=False)
        embed.add_field(name=f"📋 {texts.APP_FIELD_Q2_LABEL}", value=f"```\n{q2}\n```", inline=False)
        embed.add_field(name=f"📋 {texts.APP_FIELD_Q3_LABEL}", value=f"```\n{q3}\n```", inline=False)
        embed.add_field(name=f"📋 {texts.APP_FIELD_Q4_LABEL}", value=f"```\n{q4}\n```", inline=False)
        embed.set_footer(text="OnyxTicketTool • Заявка на рассмотрении")

        ping_text = f"<@&{config.ROLE_APP_PING_ID}> {interaction.user.mention}" if staff_role else interaction.user.mention
        view = AppTicketView(self)
        await channel.send(content=ping_text, embed=embed, view=view)

        await interaction.followup.send(
            f"✅ Ваша заявка успешно создана в канале {channel.mention}!",
            ephemeral=True
        )

        asyncio.create_task(self._start_ai_review(channel, interaction.user, nickname, q1))

    async def _start_ai_review(self, channel: discord.TextChannel, applicant: discord.User | discord.Member, nickname: str, age_text: str):
        if not config.GEMINI_API_KEY:
            return

        age = ai_reviewer.extract_age(age_text)
        if age is not None and age < 13:
            staff_role = channel.guild.get_role(config.ROLE_APP_PING_ID)
            staff_ping = staff_role.mention if staff_role else "Администрация"
            warning_embed = discord.Embed(
                title="⚠️ Возрастной порог (< 13 лет)",
                description=(
                    f"Кандидат {applicant.mention} указал возраст: **{age} лет** (минимальный порог: 13 лет).\n"
                    f"Автоматическая проверка приостановлена. {staff_ping}, примите решение вручную."
                ),
                color=texts.COLOR_WARNING
            )
            await channel.send(content=f"⚠️ {staff_ping}", embed=warning_embed)
            return

        questions = await ai_reviewer.generate_quiz()
        self.active_quizzes[channel.id] = {
            "user_id": applicant.id,
            "nickname": nickname,
            "questions": questions,
            "current_index": 0,
            "processing": False
        }

        quiz_embed = discord.Embed(
            title="🤖 Проверка знаний правил сервера",
            description=(
                f"👋 Привет, {applicant.mention}!\n\n"
                "Перед вступлением на сервер ознакомьтесь с правилами проекта:\n"
                "📖 **[Вики правил Onyx](https://dedys-s-organization.gitbook.io/onyx-wiki/pravila-servera/vstuplenie)**\n\n"
                "Я задам вам **3 контрольных вопроса** по правилам (по очереди).\n"
                "Для прохождения достаточно правильно ответить **хотя бы на 1 вопрос**!\n"
                "Отвечайте прямо в этот чат своими словами."
            ),
            color=texts.COLOR_PRIMARY
        )
        first_q = questions[0]["question"]
        quiz_embed.add_field(name="❓ Вопрос 1 из 3", value=f"**{first_q}**", inline=False)
        quiz_embed.set_footer(text="Onyx AI Reviewer • Ответы есть на вики правил")
        await channel.send(embed=quiz_embed)

    async def create_support_channel(
        self,
        interaction: discord.Interaction,
        subject: str,
        details: str
    ):
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        category = guild.get_channel(config.CATEGORY_SUPPORT_ID)
        if not isinstance(category, discord.CategoryChannel):
            await interaction.followup.send(
                "❌ Категория поддержки не найдена или не настроена (CATEGORY_SUPPORT_ID).",
                ephemeral=True
            )
            return

        staff_role = guild.get_role(config.ROLE_SUPPORT_PING_ID)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False, view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                attach_files=True,
                embed_links=True
            ),
            guild.me: discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                manage_messages=True
            )
        }

        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                attach_files=True,
                embed_links=True,
                manage_messages=True
            )

        channel_name = clean_channel_name("помощь", interaction.user.name)

        try:
            channel = await category.create_text_channel(
                name=channel_name,
                overwrites=overwrites,
                topic=f"Тикет поддержки: {subject} (Автор: {interaction.user})"
            )
        except discord.HTTPException as e:
            logger.error(f"Не удалось создать канал поддержки: {e}")
            await interaction.followup.send("❌ Не удалось создать канал тикета.", ephemeral=True)
            return

        await database.create_ticket(
            channel_id=channel.id,
            guild_id=guild.id,
            user_id=interaction.user.id,
            ticket_type="support"
        )

        embed = discord.Embed(
            title=texts.SUPPORT_CHANNEL_EMBED_TITLE,
            description=texts.SUPPORT_CHANNEL_EMBED_DESC,
            color=texts.COLOR_SUPPORT,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="👤 Автор тикета", value=f"{interaction.user.mention} (`{interaction.user}`)", inline=True)
        embed.add_field(name="📌 Тема", value=f"`{subject}`", inline=True)
        embed.add_field(name="📝 Подробное описание", value=f"```\n{details}\n```", inline=False)
        embed.set_footer(text="OnyxTicketTool • Поддержка")

        ping_text = f"<@&{config.ROLE_SUPPORT_PING_ID}> {interaction.user.mention}" if staff_role else interaction.user.mention
        view = StandardTicketView(self)
        await channel.send(content=ping_text, embed=embed, view=view)

        await interaction.followup.send(
            f"✅ Ваше обращение создано в канале {channel.mention}!",
            ephemeral=True
        )

    async def create_terror_channel(
        self,
        interaction: discord.Interaction,
        target: str,
        members: str,
        time_val: str,
        plan: str
    ):
        await interaction.response.defer(ephemeral=True)

        guild = interaction.guild
        category = guild.get_channel(config.CATEGORY_TERROR_ID)
        if not isinstance(category, discord.CategoryChannel):
            await interaction.followup.send(
                "❌ Категория терактов не найдена или не настроена (CATEGORY_TERROR_ID).",
                ephemeral=True
            )
            return

        staff_role = guild.get_role(config.ROLE_TERROR_PING_ID)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False, view_channel=False),
            interaction.user: discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                attach_files=True,
                embed_links=True
            ),
            guild.me: discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                manage_channels=True,
                manage_messages=True
            )
        }

        if staff_role:
            overwrites[staff_role] = discord.PermissionOverwrite(
                read_messages=True,
                view_channel=True,
                send_messages=True,
                attach_files=True,
                embed_links=True,
                manage_messages=True
            )

        channel_name = clean_channel_name("теракт", interaction.user.name)

        try:
            channel = await category.create_text_channel(
                name=channel_name,
                overwrites=overwrites,
                topic=f"Заявка на теракт: {target} (Автор: {interaction.user})"
            )
        except discord.HTTPException as e:
            logger.error(f"Не удалось создать канал теракта: {e}")
            await interaction.followup.send("❌ Не удалось создать канал тикета.", ephemeral=True)
            return

        await database.create_ticket(
            channel_id=channel.id,
            guild_id=guild.id,
            user_id=interaction.user.id,
            ticket_type="terror"
        )

        embed = discord.Embed(
            title=texts.TERROR_CHANNEL_EMBED_TITLE,
            description=texts.TERROR_CHANNEL_EMBED_DESC,
            color=texts.COLOR_TERROR,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="👤 Инициатор", value=f"{interaction.user.mention} (`{interaction.user}`)", inline=True)
        embed.add_field(name="🎯 Объект / Цель", value=f"`{target}`", inline=True)
        embed.add_field(name="👥 Участники", value=f"`{members}`", inline=False)
        embed.add_field(name="🕒 Время", value=f"`{time_val}`", inline=False)
        embed.add_field(name="💣 План", value=f"```\n{plan}\n```", inline=False)
        embed.set_footer(text="OnyxTicketTool • Согласование теракта")

        ping_text = f"<@&{config.ROLE_TERROR_PING_ID}> {interaction.user.mention}" if staff_role else interaction.user.mention
        view = StandardTicketView(self)
        await channel.send(content=ping_text, embed=embed, view=view)

        await interaction.followup.send(
            f"✅ Заявка на проведение операции создана в канале {channel.mention}!",
            ephemeral=True
        )

    async def process_application_acceptance(
        self,
        interaction: discord.Interaction | None = None,
        channel: discord.TextChannel | None = None,
        moderator_mention: str = "🤖 Onyx AI"
    ):
        if interaction:
            await interaction.response.defer()
            target_channel = interaction.channel
            moderator_text = interaction.user.mention
            closer = interaction.user
        else:
            target_channel = channel
            moderator_text = moderator_mention
            closer = target_channel.guild.me if target_channel else None

        if not target_channel or not closer:
            return

        if target_channel.id in self.active_quizzes:
            del self.active_quizzes[target_channel.id]

        ticket = await database.get_ticket(target_channel.id)
        if not ticket:
            if interaction:
                await interaction.followup.send("❌ Запись о тикете не найдена в базе данных.", ephemeral=True)
            return

        nickname = ticket.get("minecraft_nick") or "Unknown"

        supabase_success, supabase_msg = await supabase_client.add_to_whitelist(
            discord_id=str(ticket["user_id"]),
            nickname=nickname
        )

        guild = target_channel.guild
        applicant = guild.get_member(ticket["user_id"])
        if not applicant:
            try:
                applicant = await guild.fetch_member(ticket["user_id"])
            except discord.HTTPException:
                applicant = None

        role_msg = ""
        if applicant:
            if config.ROLE_WHITELIST_ID:
                role = guild.get_role(config.ROLE_WHITELIST_ID)
                if role:
                    try:
                        await applicant.add_roles(role, reason="Одобрение заявки на вайтлист")
                        role_msg += f"\n✅ Выдана Discord-роль: {role.mention}"
                    except discord.HTTPException as e:
                        logger.warning(f"Не удалось выдать роль игроку: {e}")
                        role_msg += f"\n⚠️ Не удалось выдать роль {role.mention} (проверьте права бота)."

            if config.ROLE_REMOVE_ID:
                remove_role = guild.get_role(config.ROLE_REMOVE_ID)
                if remove_role:
                    try:
                        await applicant.remove_roles(remove_role, reason="Одобрение заявки на вайтлист")
                        role_msg += f"\n🗑️ Снята Discord-роль: {remove_role.mention}"
                    except discord.HTTPException as e:
                        logger.warning(f"Не удалось снять роль с игрока: {e}")
                        role_msg += f"\n⚠️ Не удалось снять роль {remove_role.mention} (проверьте права бота)."

            try:
                await applicant.edit(nick=nickname, reason="Синхронизация никнейма после принятия заявки")
                role_msg += f"\n✏️ Установлен никнейм: `{nickname}`"
            except discord.Forbidden:
                logger.warning(f"Не удалось изменить никнейм пользователю {applicant}: недостаточно прав бота.")
            except discord.HTTPException as e:
                logger.warning(f"Ошибка при смене никнейма игроку {applicant}: {e}")

        await database.remove_rejected_user(ticket["user_id"])

        embed = discord.Embed(
            title="🎉 Заявка успешно принята!",
            description=texts.MSG_ACCEPT_CONGRATS,
            color=texts.COLOR_SUCCESS,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🎮 Игровой ник", value=f"`{nickname}`", inline=True)
        embed.add_field(name="🛡️ Модератор", value=moderator_text, inline=True)
        embed.add_field(name="📡 Статус вайтлиста", value=f"{supabase_msg}{role_msg}", inline=False)
        embed.set_footer(text="Onyx Whitelist • Supabase")

        await target_channel.send(
            content=applicant.mention if applicant else None,
            embed=embed
        )

        if applicant:
            try:
                dm_embed = discord.Embed(
                    title="🎉 Ваша заявка одобрена!",
                    description=(
                        f"Поздравляем! Ваша заявка на сервере **{guild.name}** была принята ({moderator_text})!\n\n"
                        f"**Игровой никнейм:** `{nickname}`\n"
                        f"{supabase_msg}\n\n"
                        "Желаем приятной игры на сервере!"
                    ),
                    color=texts.COLOR_SUCCESS
                )
                await applicant.send(embed=dm_embed)
            except (discord.Forbidden, discord.HTTPException):
                pass

        await target_channel.send("⏳ **Заявка одобрена.** Канал будет залогирован и автоматически удален через 5 секунд...")

        await asyncio.sleep(5)
        await self._archive_and_delete_channel(
            channel=target_channel,
            ticket=ticket,
            closer=closer
        )

    async def process_application_rejection(
        self,
        interaction: discord.Interaction | None = None,
        reason: str = "Не указана",
        message_id: int | None = None,
        channel: discord.TextChannel | None = None,
        moderator_mention: str = "🤖 Onyx AI"
    ):
        if interaction:
            await interaction.response.defer()
            target_channel = interaction.channel
            moderator_text = interaction.user.mention
            closer = interaction.user
        else:
            target_channel = channel
            moderator_text = moderator_mention
            closer = target_channel.guild.me if target_channel else None

        if not target_channel or not closer:
            return

        if target_channel.id in self.active_quizzes:
            del self.active_quizzes[target_channel.id]

        ticket = await database.get_ticket(target_channel.id)
        if not ticket:
            if interaction:
                await interaction.followup.send("❌ Запись о тикете не найдена.", ephemeral=True)
            return

        await database.add_rejected_user(ticket["user_id"], reason)

        guild = target_channel.guild
        applicant = guild.get_member(ticket["user_id"])
        if not applicant:
            try:
                applicant = await guild.fetch_member(ticket["user_id"])
            except discord.HTTPException:
                applicant = None

        embed = discord.Embed(
            title="❌ Заявка отклонена",
            description=texts.MSG_REJECT_NOTICE,
            color=texts.COLOR_DANGER,
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="🛡️ Модератор", value=moderator_text, inline=True)
        embed.add_field(name="📄 Причина отказа", value=f"```\n{reason}\n```", inline=False)
        embed.add_field(name="⏳ Повторная подача", value="Подать повторную заявку можно через **3 дня**.", inline=False)
        embed.set_footer(text="OnyxTicketTool")

        await target_channel.send(
            content=applicant.mention if applicant else None,
            embed=embed
        )

        if applicant:
            try:
                dm_embed = discord.Embed(
                    title="❌ Ваша заявка отклонена",
                    description=(
                        f"Ваша заявка на сервере **{guild.name}** была отклонена ({moderator_text}).\n\n"
                        f"**Причина отказа:**\n{reason}\n\n"
                        "Подать повторную заявку вы сможете через **3 дня**."
                    ),
                    color=texts.COLOR_DANGER
                )
                await applicant.send(embed=dm_embed)
            except (discord.Forbidden, discord.HTTPException):
                pass

        await target_channel.send("⏳ **Заявка отклонена.** Канал будет залогирован и автоматически удален через 5 секунд...")

        await asyncio.sleep(5)
        await self._archive_and_delete_channel(
            channel=target_channel,
            ticket=ticket,
            closer=closer
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        quiz = self.active_quizzes.get(message.channel.id)
        if not quiz or message.author.id != quiz["user_id"]:
            return

        if quiz.get("processing"):
            return

        quiz["processing"] = True
        try:
            async with message.channel.typing():
                q_idx = quiz["current_index"]
                current_q = quiz["questions"][q_idx]

                is_correct, feedback = await ai_reviewer.check_player_answer(
                    question=current_q["question"],
                    criteria=current_q["criteria"],
                    player_answer=message.content
                )

                if is_correct:
                    del self.active_quizzes[message.channel.id]
                    success_embed = discord.Embed(
                        title="🎉 Ответ принят!",
                        description=f"✅ {feedback}\n\nВы успешно подтвердили знание правил сервера. Одобряем вашу заявку...",
                        color=texts.COLOR_SUCCESS
                    )
                    await message.channel.send(embed=success_embed)
                    await self.process_application_acceptance(
                        channel=message.channel,
                        moderator_mention="🤖 Onyx AI (Автопроверка)"
                    )
                    return

                if q_idx + 1 < len(quiz["questions"]):
                    quiz["current_index"] += 1
                    next_q = quiz["questions"][quiz["current_index"]]["question"]
                    q_num = quiz["current_index"] + 1

                    fail_embed = discord.Embed(
                        title=f"❌ Ответ не совсем точный (Вопрос {q_idx + 1}/3)",
                        description=f"{feedback}\n\nПопробуйте ответить на следующий вопрос!\n📖 [Вики правил Onyx](https://dedys-s-organization.gitbook.io/onyx-wiki/pravila-servera/vstuplenie)",
                        color=texts.COLOR_WARNING
                    )
                    fail_embed.add_field(name=f"❓ Вопрос {q_num} из 3", value=f"**{next_q}**", inline=False)
                    await message.channel.send(embed=fail_embed)
                else:
                    del self.active_quizzes[message.channel.id]
                    if config.AI_AUTO_REJECT_FAILED:
                        fail_embed = discord.Embed(
                            title="⛔ Тест не пройден",
                            description=f"{feedback}\n\nК сожалению, вы не смогли правильно ответить ни на один из 3 вопросов. Заявка отклонена.",
                            color=texts.COLOR_DANGER
                        )
                        await message.channel.send(embed=fail_embed)
                        await self.process_application_rejection(
                            channel=message.channel,
                            reason="Не сдан тест на знание правил (0 из 3 правильных ответов)",
                            moderator_mention="🤖 Onyx AI (Автопроверка)"
                        )
                    else:
                        staff_role = message.guild.get_role(config.ROLE_APP_PING_ID)
                        staff_ping = staff_role.mention if staff_role else "Администрация"
                        staff_embed = discord.Embed(
                            title="⚠️ Контрольные вопросы завершены",
                            description=(
                                f"{feedback}\n\n"
                                f"Кандидат {message.author.mention} не ответил верно на 3 вопроса.\n"
                                f"Решение передано администрации сервера."
                            ),
                            color=texts.COLOR_WARNING
                        )
                        await message.channel.send(
                            content=f"⚠️ {staff_ping} Кандидат {message.author.mention} не сдал контрольные вопросы по правилам. Примите решение вручную.",
                            embed=staff_embed
                        )
        finally:
            if message.channel.id in self.active_quizzes:
                self.active_quizzes[message.channel.id]["processing"] = False

    async def close_and_delete_ticket(self, interaction: discord.Interaction):
        channel = interaction.channel
        ticket = await database.get_ticket(channel.id)

        await channel.send(texts.MSG_CLOSING_NOTICE)
        await asyncio.sleep(2)
        await self._archive_and_delete_channel(channel, ticket, closer=interaction.user)

    async def _archive_and_delete_channel(
        self,
        channel: discord.TextChannel,
        ticket: dict | None,
        closer: discord.User | discord.Member
    ):
        if channel.id in self.active_quizzes:
            del self.active_quizzes[channel.id]

        await database.close_ticket(channel.id, closer.id)

        if config.ENABLE_LOGS and config.LOG_CHANNEL_ID:
            log_channel = channel.guild.get_channel(config.LOG_CHANNEL_ID)
            if isinstance(log_channel, discord.TextChannel):
                try:
                    await self._generate_and_send_log(channel, ticket, closer, log_channel)
                except Exception as e:
                    logger.exception(f"Ошибка при сохранении транскрипта тикета #{channel.name}: {e}")

        try:
            await channel.delete(reason=f"Тикет #{channel.name} закрыт пользователем {closer}")
        except discord.HTTPException as e:
            logger.error(f"Не удалось удалить канал #{channel.name}: {e}")

    async def _generate_and_send_log(
        self,
        channel: discord.TextChannel,
        ticket: dict | None,
        closer: discord.User | discord.Member,
        log_channel: discord.TextChannel
    ):
        messages = [msg async for msg in channel.history(limit=1000, oldest_first=True)]

        ticket_type_name = {
            "app": "Заявка на сервер",
            "support": "Поддержка / Жалоба",
            "terror": "Заявка на теракт"
        }.get(ticket.get("ticket_type") if ticket else "", "Обращение")

        author_id = ticket.get("user_id") if ticket else "Неизвестно"
        author_mention = f"<@{author_id}>" if author_id != "Неизвестно" else "Неизвестно"
        nick = ticket.get("minecraft_nick") if ticket else None

        created_at_raw = ticket.get("created_at") if ticket else None
        created_str = format_datetime(created_at_raw)
        closed_str = datetime.utcnow().strftime("%d.%m.%Y %H:%M:%S (UTC)")

        lines = [
            "=" * 70,
            "                        ТРАНСКРИПТ ОБРАЩЕНИЯ",
            "=" * 70,
            f"Канал:            #{channel.name} (ID: {channel.id})",
            f"Категория:        {ticket_type_name}",
            f"Автор тикета:     {author_mention} (ID: {author_id})",
            f"Minecraft ник:    {nick if nick else 'Не указан'}",
            f"Дата создания:    {created_str}",
            f"Дата закрытия:    {closed_str}",
            f"Закрыл:           {closer} (ID: {closer.id})",
            f"Всего сообщений:  {len(messages)}",
            "=" * 70,
            ""
        ]

        for msg in messages:
            timestamp = msg.created_at.strftime("%d.%m.%Y %H:%M:%S")
            author_tag = f"{msg.author.name} (ID: {msg.author.id})"
            content = msg.clean_content or "[Вложение / Системное сообщение]"

            lines.append(f"[{timestamp}] {author_tag}:")
            lines.append(f"  {content}")

            for att in msg.attachments:
                lines.append(f"  📎 Вложение: {att.filename} -> {att.url}")

            lines.append("")

        full_text = "\r\n".join(lines)

        file_bytes = io.BytesIO(full_text.encode("utf-8-sig"))
        transcript_file = discord.File(file_bytes, filename=f"transcript-{channel.name}.txt")

        log_embed = discord.Embed(
            title=f"📁 Закрыт тикет: #{channel.name}",
            color=texts.COLOR_INFO,
            timestamp=discord.utils.utcnow()
        )
        log_embed.add_field(name="Категория", value=ticket_type_name, inline=True)
        log_embed.add_field(name="Автор тикета", value=author_mention, inline=True)
        log_embed.add_field(name="Закрыл", value=closer.mention, inline=True)

        if nick:
            log_embed.add_field(name="Minecraft ник", value=f"`{nick}`", inline=True)

        log_embed.add_field(name="Сообщений", value=str(len(messages)), inline=True)
        log_embed.set_footer(text=f"ID канала: {channel.id}")

        await log_channel.send(embed=log_embed, file=transcript_file)


async def setup(bot: commands.Bot):
    await bot.add_cog(TicketManager(bot))
