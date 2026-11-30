import re
import discord
from discord import ui
import texts

NICK_REGEX = re.compile(r"^[a-zA-Z0-9_]{3,16}$")

class ApplicationModal(ui.Modal, title=texts.MODAL_APP_TITLE):
    def __init__(self, ticket_manager):
        super().__init__()
        self.ticket_manager = ticket_manager

        self.nick = ui.TextInput(
            label=texts.APP_FIELD_NICK_LABEL,
            placeholder=texts.APP_FIELD_NICK_PLACEHOLDER,
            min_length=3,
            max_length=16,
            style=discord.TextStyle.short,
            required=True
        )
        self.q1 = ui.TextInput(
            label=texts.APP_FIELD_Q1_LABEL,
            placeholder=texts.APP_FIELD_Q1_PLACEHOLDER,
            style=discord.TextStyle.short,
            max_length=100,
            required=True
        )
        self.q2 = ui.TextInput(
            label=texts.APP_FIELD_Q2_LABEL,
            placeholder=texts.APP_FIELD_Q2_PLACEHOLDER,
            style=discord.TextStyle.short,
            max_length=200,
            required=True
        )
        self.q3 = ui.TextInput(
            label=texts.APP_FIELD_Q3_LABEL,
            placeholder=texts.APP_FIELD_Q3_PLACEHOLDER,
            style=discord.TextStyle.paragraph,
            max_length=1000,
            required=True
        )
        self.q4 = ui.TextInput(
            label=texts.APP_FIELD_Q4_LABEL,
            placeholder=texts.APP_FIELD_Q4_PLACEHOLDER,
            style=discord.TextStyle.short,
            max_length=200,
            required=True
        )

        self.add_item(self.nick)
        self.add_item(self.q1)
        self.add_item(self.q2)
        self.add_item(self.q3)
        self.add_item(self.q4)

    async def on_submit(self, interaction: discord.Interaction):
        nick_val = self.nick.value.strip()
        if not NICK_REGEX.match(nick_val):
            await interaction.response.send_message(
                "❌ **Некорректный никнейм Minecraft!**\n"
                "Ник должен содержать от 3 до 16 символов (только латинские буквы, цифры и символ подчеркивания `_`).",
                ephemeral=True
            )
            return

        await self.ticket_manager.create_app_channel(
            interaction=interaction,
            nickname=nick_val,
            q1=self.q1.value.strip(),
            q2=self.q2.value.strip(),
            q3=self.q3.value.strip(),
            q4=self.q4.value.strip()
        )


class SupportModal(ui.Modal, title=texts.MODAL_SUPPORT_TITLE):
    def __init__(self, ticket_manager):
        super().__init__()
        self.ticket_manager = ticket_manager

        self.subject = ui.TextInput(
            label=texts.SUPPORT_FIELD_SUBJECT_LABEL,
            placeholder=texts.SUPPORT_FIELD_SUBJECT_PLACEHOLDER,
            min_length=3,
            max_length=100,
            style=discord.TextStyle.short,
            required=True
        )
        self.details = ui.TextInput(
            label=texts.SUPPORT_FIELD_DETAILS_LABEL,
            placeholder=texts.SUPPORT_FIELD_DETAILS_PLACEHOLDER,
            style=discord.TextStyle.paragraph,
            max_length=1500,
            required=True
        )

        self.add_item(self.subject)
        self.add_item(self.details)

    async def on_submit(self, interaction: discord.Interaction):
        await self.ticket_manager.create_support_channel(
            interaction=interaction,
            subject=self.subject.value.strip(),
            details=self.details.value.strip()
        )


class TerrorModal(ui.Modal, title=texts.MODAL_TERROR_TITLE):
    def __init__(self, ticket_manager):
        super().__init__()
        self.ticket_manager = ticket_manager

        self.target = ui.TextInput(
            label=texts.TERROR_FIELD_TARGET_LABEL,
            placeholder=texts.TERROR_FIELD_TARGET_PLACEHOLDER,
            min_length=2,
            max_length=100,
            style=discord.TextStyle.short,
            required=True
        )
        self.members = ui.TextInput(
            label=texts.TERROR_FIELD_MEMBERS_LABEL,
            placeholder=texts.TERROR_FIELD_MEMBERS_PLACEHOLDER,
            min_length=2,
            max_length=300,
            style=discord.TextStyle.short,
            required=True
        )
        self.time_val = ui.TextInput(
            label=texts.TERROR_FIELD_TIME_LABEL,
            placeholder=texts.TERROR_FIELD_TIME_PLACEHOLDER,
            min_length=1,
            max_length=100,
            style=discord.TextStyle.short,
            required=True
        )
        self.plan = ui.TextInput(
            label=texts.TERROR_FIELD_PLAN_LABEL,
            placeholder=texts.TERROR_FIELD_PLAN_PLACEHOLDER,
            style=discord.TextStyle.paragraph,
            max_length=1500,
            required=True
        )

        self.add_item(self.target)
        self.add_item(self.members)
        self.add_item(self.time_val)
        self.add_item(self.plan)

    async def on_submit(self, interaction: discord.Interaction):
        await self.ticket_manager.create_terror_channel(
            interaction=interaction,
            target=self.target.value.strip(),
            members=self.members.value.strip(),
            time_val=self.time_val.value.strip(),
            plan=self.plan.value.strip()
        )


class RejectReasonModal(ui.Modal, title=texts.MODAL_REJECT_TITLE):
    def __init__(self, ticket_manager, message_id: int):
        super().__init__()
        self.ticket_manager = ticket_manager
        self.message_id = message_id

        self.reason = ui.TextInput(
            label=texts.REJECT_FIELD_REASON_LABEL,
            placeholder=texts.REJECT_FIELD_REASON_PLACEHOLDER,
            style=discord.TextStyle.paragraph,
            max_length=500,
            required=False
        )
        self.add_item(self.reason)

    async def on_submit(self, interaction: discord.Interaction):
        reason_text = self.reason.value.strip() if self.reason.value else "Не указана"
        await self.ticket_manager.process_application_rejection(
            interaction=interaction,
            reason=reason_text,
            message_id=self.message_id
        )


class RulesQuizModal(ui.Modal, title="Проверка правил (3 вопроса)"):
    def __init__(self, ticket_manager, questions: list):
        super().__init__()
        self.ticket_manager = ticket_manager
        self.questions = questions

        self.ans1 = ui.TextInput(
            label=questions[0]["label"][:45],
            placeholder="Ваш ответ кратко...",
            style=discord.TextStyle.short,
            max_length=200,
            required=True
        )
        self.ans2 = ui.TextInput(
            label=questions[1]["label"][:45],
            placeholder="Ваш ответ кратко...",
            style=discord.TextStyle.short,
            max_length=200,
            required=True
        )
        self.ans3 = ui.TextInput(
            label=questions[2]["label"][:45],
            placeholder="Ваш ответ кратко...",
            style=discord.TextStyle.short,
            max_length=200,
            required=True
        )

        self.add_item(self.ans1)
        self.add_item(self.ans2)
        self.add_item(self.ans3)

    async def on_submit(self, interaction: discord.Interaction):
        answers = [
            self.ans1.value.strip(),
            self.ans2.value.strip(),
            self.ans3.value.strip()
        ]
        await self.ticket_manager.process_quiz_submission(
            interaction=interaction,
            questions=self.questions,
            answers=answers
        )
