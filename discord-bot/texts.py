COLOR_PRIMARY = 0xB50AFF
COLOR_SUCCESS = 0x57F287
COLOR_DANGER = 0xED4245
COLOR_WARNING = 0xFEE75C
COLOR_SUPPORT = 0xB50AFF
COLOR_TERROR = 0xB50AFF
COLOR_INFO = 0xB50AFF

MAIN_PANEL_TITLE = "Центр обращений и заявок"
MAIN_PANEL_DESCRIPTION = (
    "Добро пожаловать в центр поддержки сервера!\n\n"
    "Выберите необходимую категорию обращения, нажав соответствующую кнопку ниже:\n\n"
    "📝 **Заявка на сервер** — подача анкеты на получение проходки в вайтлист сервера.\n"
    "🛠️ **Поддержка / Жалоба** — обращение по техническим проблемам, багам или жалобам на игроков.\n"
    "💣 **Заявка на теракт** — регистрация и согласование плана теракта или масштабной военной операции.\n\n"
    "> *Обратите внимание: разрешено иметь не более одного активного тикета в каждой категории.*"
)
MAIN_PANEL_FOOTER = "OnyxTicketTool • Нажмите кнопку для создания тикета"

BUTTON_LABEL_APP = "Заявка на сервер"
BUTTON_LABEL_SUPPORT = "Поддержка / Жалоба"
BUTTON_LABEL_TERROR = "Заявка на теракт"

MODAL_APP_TITLE = "Заявка"

APP_FIELD_NICK_LABEL = "1. Ваш никнейм?"
APP_FIELD_NICK_PLACEHOLDER = None

APP_FIELD_Q1_LABEL = "2. Ваш возраст?"
APP_FIELD_Q1_PLACEHOLDER = None

APP_FIELD_Q2_LABEL = "3. Откуда узнали о сервере?"
APP_FIELD_Q2_PLACEHOLDER = None

APP_FIELD_Q3_LABEL = "4. Какие планы на игру?"
APP_FIELD_Q3_PLACEHOLDER = "И сколько готовы уделить времени?"

APP_FIELD_Q4_LABEL = "5. Вы прочитали правила сервера?"
APP_FIELD_Q4_PLACEHOLDER = "Правила сервера находятся в канале 🧭・навигация"

APP_CHANNEL_EMBED_TITLE = "📝 Новая заявка на сервер"
APP_CHANNEL_EMBED_DESC = (
    "Благодарим за подачу анкеты! Ваша заявка передана на рассмотрение администрации сервера.\n"
    "Пожалуйста, ожидайте решения модерации. Не создавайте дубликаты обращения."
)

MODAL_SUPPORT_TITLE = "Обращение в службу поддержки"

SUPPORT_FIELD_SUBJECT_LABEL = "Тема обращения"
SUPPORT_FIELD_SUBJECT_PLACEHOLDER = "Например: баг, дюп, чит, вопрос, проблема с заходом и тд"

SUPPORT_FIELD_DETAILS_LABEL = "Подробное описание ситуации"
SUPPORT_FIELD_DETAILS_PLACEHOLDER = "Опишите проблему либо вопрос как можно подробнее"

SUPPORT_CHANNEL_EMBED_TITLE = "🛠️ Обращение в поддержку"
SUPPORT_CHANNEL_EMBED_DESC = (
    "Ваше обращение принято сотрудниками технической поддержки.\n"
    "Если у вас есть **скриншоты, видеозаписи или координаты**, отправьте их прямо в этот чат!"
)

MODAL_TERROR_TITLE = "Регистрация плана теракта"

TERROR_FIELD_TARGET_LABEL = "Цель теракта"
TERROR_FIELD_TARGET_PLACEHOLDER = "Укажите цель, локацию или игрока"

TERROR_FIELD_MEMBERS_LABEL = "Участники"
TERROR_FIELD_MEMBERS_PLACEHOLDER = "Перечислите никнеймы сообщников"

TERROR_FIELD_TIME_LABEL = "Планируемая дата и время"
TERROR_FIELD_TIME_PLACEHOLDER = None

TERROR_FIELD_PLAN_LABEL = "План проведения и мотив"
TERROR_FIELD_PLAN_PLACEHOLDER = None

TERROR_CHANNEL_EMBED_TITLE = "💣 Заявка на проведение теракта"
TERROR_CHANNEL_EMBED_DESC = (
    "Ожидайте проверки и одобрения от администрации. До согласования начинать теракт запрещено!"
)

MODAL_REJECT_TITLE = "Причина отклонения заявки"
REJECT_FIELD_REASON_LABEL = "Причина отказа"
REJECT_FIELD_REASON_PLACEHOLDER = "Укажите причину (необязательно, например: Неполные ответы в анкете)"

BTN_ACCEPT_LABEL = "Принять заявку"
BTN_REJECT_LABEL = "Отклонить заявку"
BTN_CLOSE_LABEL = "Закрыть тикет"
BTN_CONFIRM_CLOSE_LABEL = "Подтвердить закрытие"
BTN_CANCEL_LABEL = "Отмена"

MSG_ACCEPT_CONGRATS = (
    "🎉 **Поздравляем! Ваша заявка на сервер успешно одобрена!**\n\n"
    "Добро пожаловать в наше игровое сообщество! Желаем вам приятной и комфортной игры.\n"
    "Если возникнут вопросы, вы всегда можете обратиться в категорию поддержки."
)

MSG_REJECT_NOTICE = (
    "❌ **К сожалению, ваша заявка была отклонена.**\n\n"
    "Вы можете учесть указанные замечания и подать новую заявку позже."
)

MSG_NO_PERMS_REVIEW = "⛔ У вас нет прав для рассмотрения заявок."
MSG_NO_PERMS_CLOSE = "⛔ У вас нет прав для закрытия данного тикета."
MSG_SPAM_LIMIT = "⚠️ У вас уже есть активный тикет в этой категории: {channel_mention}. Пожалуйста, закройте его перед созданием нового."

MSG_CLOSING_NOTICE = "🔒 Тикет будет закрыт и удален через несколько секунд..."
