import time
import discord
from discord import ui
import config
import texts
import database
import random
from views.modals import ApplicationModal, SupportModal, TerrorModal, RejectReasonModal, RulesQuizModal

def has_app_review_permission(member: discord.Member) -> bool:
    if member.guild_permissions.administrator:
        return True
    return any(role.id == config.ROLE_APP_PING_ID for role in member.roles)

def has_close_permission(member: discord.Member, ticket: dict) -> bool:
    if member.id == ticket.get("user_id"):
        return True
    if member.guild_permissions.administrator:
        return True
    staff_roles = {config.ROLE_APP_PING_ID, config.ROLE_SUPPORT_PING_ID, config.ROLE_TERROR_PING_ID}
    return any(role.id in staff_roles for role in member.roles)


class MainMenuTicketView(ui.View):
    def __init__(self, ticket_manager=None):
        super().__init__(timeout=None)
        self.ticket_manager = ticket_manager

    @ui.button(
        label=texts.BUTTON_LABEL_APP,
        style=discord.ButtonStyle.primary,
        emoji="📝",
        custom_id="astanix_btn_app"
    )
    async def btn_app_callback(self, interaction: discord.Interaction, button: ui.Button):
        if config.ROLE_WHITELIST_ID and isinstance(interaction.user, discord.Member):
            if any(role.id == config.ROLE_WHITELIST_ID for role in interaction.user.roles):
                await interaction.response.send_message(
                    "⛔ **Вы уже находитесь в вайтлисте сервера!**\n"
                    "У вас уже есть роль одобренного игрока. Повторная подача заявки не требуется.",
                    ephemeral=True
                )
                return

        rejection = await database.get_rejected_user(interaction.user.id)
        if rejection:
            rejected_at = rejection["rejected_at"]
            now = int(time.time())
            cooldown_seconds = 3 * 24 * 3600
            remaining = (rejected_at + cooldown_seconds) - now
            if remaining > 0:
                unban_epoch = rejected_at + cooldown_seconds
                reason = rejection.get("reason") or "Не указана"
                await interaction.response.send_message(
                    f"⛔ **Ваша предыдущая заявка была отклонена.**\n\n"
                    f"📄 **Причина отказа:** `{reason}`\n"
                    f"⏳ **Повторная подача станет доступна:** <t:{unban_epoch}:R> (<t:{unban_epoch}:f>).\n"
                    f"Пожалуйста, ожидайте истечения кулдауна перед подачей новой анкеты.",
                    ephemeral=True
                )
                return
            else:
                await database.remove_rejected_user(interaction.user.id)

        active = await database.get_open_ticket(interaction.user.id, "app")
        if active:
            await interaction.response.send_message(
                texts.MSG_SPAM_LIMIT.format(channel_mention=f"<#{active['channel_id']}>"),
                ephemeral=True
            )
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        await interaction.response.send_modal(ApplicationModal(manager))

    @ui.button(
        label=texts.BUTTON_LABEL_SUPPORT,
        style=discord.ButtonStyle.secondary,
        emoji="🛠️",
        custom_id="astanix_btn_support"
    )
    async def btn_support_callback(self, interaction: discord.Interaction, button: ui.Button):
        active = await database.get_open_ticket(interaction.user.id, "support")
        if active:
            await interaction.response.send_message(
                texts.MSG_SPAM_LIMIT.format(channel_mention=f"<#{active['channel_id']}>"),
                ephemeral=True
            )
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        await interaction.response.send_modal(SupportModal(manager))

    @ui.button(
        label=texts.BUTTON_LABEL_TERROR,
        style=discord.ButtonStyle.danger,
        emoji="💣",
        custom_id="astanix_btn_terror"
    )
    async def btn_terror_callback(self, interaction: discord.Interaction, button: ui.Button):
        active = await database.get_open_ticket(interaction.user.id, "terror")
        if active:
            await interaction.response.send_message(
                texts.MSG_SPAM_LIMIT.format(channel_mention=f"<#{active['channel_id']}>"),
                ephemeral=True
            )
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        await interaction.response.send_modal(TerrorModal(manager))


class AppTicketView(ui.View):
    def __init__(self, ticket_manager=None):
        super().__init__(timeout=None)
        self.ticket_manager = ticket_manager

    @ui.button(
        label=texts.BTN_ACCEPT_LABEL,
        style=discord.ButtonStyle.success,
        emoji="✅",
        custom_id="astanix_btn_app_accept"
    )
    async def btn_accept_callback(self, interaction: discord.Interaction, button: ui.Button):
        member = interaction.user
        if not isinstance(member, discord.Member) or not has_app_review_permission(member):
            await interaction.response.send_message(texts.MSG_NO_PERMS_REVIEW, ephemeral=True)
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        await manager.process_application_acceptance(interaction)

    @ui.button(
        label=texts.BTN_REJECT_LABEL,
        style=discord.ButtonStyle.danger,
        emoji="❌",
        custom_id="astanix_btn_app_reject"
    )
    async def btn_reject_callback(self, interaction: discord.Interaction, button: ui.Button):
        member = interaction.user
        if not isinstance(member, discord.Member) or not has_app_review_permission(member):
            await interaction.response.send_message(texts.MSG_NO_PERMS_REVIEW, ephemeral=True)
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        await interaction.response.send_modal(RejectReasonModal(manager, interaction.message.id))

    @ui.button(
        label=texts.BTN_CLOSE_LABEL,
        style=discord.ButtonStyle.secondary,
        emoji="🔒",
        custom_id="astanix_btn_app_close"
    )
    async def btn_close_callback(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)

        ticket = await database.get_ticket(interaction.channel_id)
        if not ticket:
            await interaction.followup.send("❌ Информация о тикете не найдена в базе данных.", ephemeral=True)
            return

        member = interaction.user
        if not isinstance(member, discord.Member) or not has_close_permission(member, ticket):
            await interaction.followup.send(texts.MSG_NO_PERMS_CLOSE, ephemeral=True)
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        view = CloseConfirmView(manager)
        await interaction.followup.send(
            "⚠️ **Вы уверены, что хотите закрыть и удалить этот тикет?**",
            view=view,
            ephemeral=True
        )


class StandardTicketView(ui.View):
    def __init__(self, ticket_manager=None):
        super().__init__(timeout=None)
        self.ticket_manager = ticket_manager

    @ui.button(
        label=texts.BTN_CLOSE_LABEL,
        style=discord.ButtonStyle.secondary,
        emoji="🔒",
        custom_id="astanix_btn_std_close"
    )
    async def btn_close_callback(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)

        ticket = await database.get_ticket(interaction.channel_id)
        if not ticket:
            await interaction.followup.send("❌ Информация о тикете не найдена в базе данных.", ephemeral=True)
            return

        member = interaction.user
        if not isinstance(member, discord.Member) or not has_close_permission(member, ticket):
            await interaction.followup.send(texts.MSG_NO_PERMS_CLOSE, ephemeral=True)
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        view = CloseConfirmView(manager)
        await interaction.followup.send(
            "⚠️ **Вы уверены, что хотите закрыть и удалить этот тикет?**",
            view=view,
            ephemeral=True
        )


class CloseConfirmView(ui.View):
    def __init__(self, ticket_manager):
        super().__init__(timeout=60)
        self.ticket_manager = ticket_manager

    @ui.button(
        label=texts.BTN_CONFIRM_CLOSE_LABEL,
        style=discord.ButtonStyle.danger,
        emoji="🗑️"
    )
    async def confirm_callback(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)
        for child in self.children:
            child.disabled = True
        try:
            await interaction.edit_original_response(content="⏳ Закрытие тикета выполняется...", view=None)
        except discord.HTTPException:
            pass
        await self.ticket_manager.close_and_delete_ticket(interaction)

    @ui.button(
        label=texts.BTN_CANCEL_LABEL,
        style=discord.ButtonStyle.secondary,
        emoji="✖️"
    )
    async def cancel_callback(self, interaction: discord.Interaction, button: ui.Button):
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Действие отменено.", view=None)


class RulesQuizPromptView(ui.View):
    def __init__(self, ticket_manager=None):
        super().__init__(timeout=None)
        self.ticket_manager = ticket_manager

    @ui.button(
        label="Пройти опросник",
        style=discord.ButtonStyle.primary,
        emoji="📝",
        custom_id="onyx_btn_start_quiz"
    )
    async def btn_start_quiz(self, interaction: discord.Interaction, button: ui.Button):
        ticket = await database.get_ticket(interaction.channel_id)
        if ticket and interaction.user.id != ticket.get("user_id"):
            await interaction.response.send_message(
                "⛔ Этот опросник предназначен только для автора заявки.",
                ephemeral=True
            )
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        questions = random.sample(texts.QUIZ_QUESTIONS, 3)
        modal = RulesQuizModal(manager, questions)
        await interaction.response.send_modal(modal)

    @ui.button(
        label=texts.BTN_CLOSE_LABEL,
        style=discord.ButtonStyle.secondary,
        emoji="🔒",
        custom_id="onyx_btn_close_quiz"
    )
    async def btn_close_callback(self, interaction: discord.Interaction, button: ui.Button):
        await interaction.response.defer(ephemeral=True)
        ticket = await database.get_ticket(interaction.channel_id)
        if not ticket:
            await interaction.followup.send("❌ Информация о тикете не найдена.", ephemeral=True)
            return

        member = interaction.user
        if not isinstance(member, discord.Member) or not has_close_permission(member, ticket):
            await interaction.followup.send(texts.MSG_NO_PERMS_CLOSE, ephemeral=True)
            return

        manager = self.ticket_manager or interaction.client.get_cog("TicketManager")
        view = CloseConfirmView(manager)
        await interaction.followup.send(
            "⚠️ **Вы уверены, что хотите закрыть и удалить этот тикет?**",
            view=view,
            ephemeral=True
        )
