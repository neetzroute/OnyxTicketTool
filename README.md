# 🎮 Onyx Whitelist & Ticket System (Supabase Edition)

Комплексная модульная система для управления доступом и обращениями на сервере Minecraft (**Paper / Purpur 1.21.x**) через **Discord**:

1. **`minecraft-plugin` (Onyx)** — легковесный Java 21 плагин под Paper API. Синхронизируется с облачной базой данных **Supabase** по защищенному REST API, кэширует никнеймы в памяти, проверяет игроков при входе и автоматически кикает нарушителей онлайн при отзыве проходки.
2. **`discord-bot`** — тикет-бот на Python 3.11+ (`discord.py` 2.x, `aiohttp`, `aiosqlite`) с персистентными кнопками, модальными окнами, автоматическим тестированием на знание правил, логированием и аудитом сообщений.

---

## 🌟 Возможности системы

### 📋 Тикеты и подача заявок
* **3 типа тикетов:**
  * 📝 **Заявка на сервер** — анкета кандидата + интерактивный опросник по правилам.
  * 🛠️ **Поддержка / Жалоба** — обращение по техническим вопросам, багам и жалобам.
  * 💣 **Заявка на теракт** — согласование РП-терактов, бунтов и военных действий.
* **Умный процесс рассмотрения заявок:**
  1. Кандидат заполняет стартовую анкету в Discord Modal.
  2. Создается приватный канал тикета, где пингуется **только кандидат** (без лишнего спама модераторам).
  3. В канал публикуются ответы кандидата из анкеты и блок с кнопкой **«📝 Пройти опросник»**.
  4. Кандидат нажимает кнопку и отвечает на **3 контрольных вопроса** по правилам в модальном окне.
  5. После отправки опросника в канале появляются вопросы и ответы игрока.
  6. **Только на этом этапе** пингуется роль модераторов и прикрепляются кнопки управления:
     * `[✅ Принять заявку]` — автоматическое внесение ника в Supabase, выдача роли и приветствие.
     * `[❌ Отклонить заявку]` — модальное окно с указанием причины, уведомление в ЛС и кулдаун 3 дня на повторную подачу.
     * `[🔒 Закрыть тикет]` — подтверждение закрытия с архивацией логов.
* **Защита от спама:** не более одного активного обращения на пользователя в каждой категории.
* **Персистентность:** все кнопки и модальные окна сохраняют работоспособность даже после перезагрузки бота.
* **Подробные логи:** при закрытии тикета формируется полный текстовый транскрипт с парсингом всех embed-сообщений, полей и вложений в канал аудита.

### 🔄 Синхронизация вайтлиста (Supabase)
* При одобрении заявки никнейм и Discord ID моментально записываются в Supabase.
* Если игрок **покидает Discord-сервер** или у него **снимается роль вайтлиста**, бот автоматически деактивирует его статус (`is_active = false`).
* Плагин на сервере Minecraft регулярно опрашивает базу: если игрок онлайн и статус отозван — он **немедленно кикается с сервера**.

---

## ⚡ Шаг 1: Настройка базы данных Supabase

1. Зарегистрируйтесь на [supabase.com](https://supabase.com/) и создайте проект.
2. В боковом меню откройте **SQL Editor** -> нажмите **New query**.
3. Вставьте и выполните скрипт:

```sql
CREATE TABLE IF NOT EXISTS public.whitelist (
    id BIGSERIAL PRIMARY KEY,
    discord_id TEXT NOT NULL UNIQUE,
    nickname TEXT NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_whitelist_nickname ON public.whitelist (LOWER(nickname));
CREATE INDEX IF NOT EXISTS idx_whitelist_discord_id ON public.whitelist (discord_id);
CREATE INDEX IF NOT EXISTS idx_whitelist_active ON public.whitelist (is_active);

GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT ALL ON TABLE public.whitelist TO anon, authenticated, service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated, service_role;

ALTER TABLE public.whitelist DISABLE ROW LEVEL SECURITY;
```

4. Перейдите в **Project Settings -> API** и сохраните:
   * **Project URL** (вид: `https://abcdefghijklm.supabase.co`)
   * **API Key** (`anon` или `service_role`).

---

## 🔌 Шаг 2: Установка плагина `Onyx` на Minecraft-сервер

### Требования:
* **Paper / Purpur / Spigot 1.21+**
* **Java 21+**

### Инструкция:
1. Поместите скомпилированный JAR-файл плагина в директорию `plugins/`.
2. Запустите сервер для генерации файла `plugins/Onyx/config.yml`.
3. Откройте `config.yml` и укажите данные Supabase:

```yaml
supabase:
  url: "https://your-project-id.supabase.co"
  api-key: "your-supabase-key"
  table: "whitelist"
  sync-interval-seconds: 30

settings:
  case-insensitive: true
  debug: false

messages:
  prefix: "&8[&bOnyx&8] "
  not-whitelisted: "&c&lВЫ НЕ В БЕЛОМ СПИСКЕ!\n\n&7Ваш игровой никнейм отсутствует в вайтлисте сервера.\n&7Подать заявку можно в Discord: &bdiscord.gg/your_server"
  kick-revoked: "&c&lДОСТУП ОТОЗВАН!\n\n&7Вы были исключены из белого списка сервера,\n&7так как покинули наш Discord или потеряли роль."
  reload-success: "&aКонфигурация и белый список успешно синхронизированы! &7(В вайтлисте: &e%count%&7)"
  reload-failed: "&cОшибка синхронизации с Supabase! Проверьте настройки."
```
4. Примените настройки командой `/onyx reload`.

### Команды плагина:
* `/onyx reload` (алиасы: `/owl`, `/wl`) — перезагрузка настроек и синхронизация списка.
* `/onyx list` — просмотр активных игроков в вайтлисте.
* `/onyx check <ник>` — проверка статуса игрока.

---

## 🤖 Шаг 3: Настройка и запуск Discord-бота

### Настройка `.env`:
В директории `discord-bot/` настройте файл `.env`:

```env
DISCORD_TOKEN=ваш_токен_бота
GUILD_ID=id_дискорд_сервера

# Категории каналов для тикетов
CATEGORY_APP_ID=id_категории_заявок
CATEGORY_SUPPORT_ID=id_категории_поддержки
CATEGORY_TERROR_ID=id_категории_терактов

# Роли для уведомлений и доступа
ROLE_APP_PING_ID=id_роли_модераторов_заявок
ROLE_SUPPORT_PING_ID=id_роли_поддержки
ROLE_TERROR_PING_ID=id_роли_кураторов_терактов
ROLE_WHITELIST_ID=id_роли_вайтлиста_игрока

# Подключение к Supabase
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-supabase-key
SUPABASE_TABLE=whitelist

# Логирование тикетов и удаленных сообщений
ENABLE_LOGS=true
LOG_CHANNEL_ID=id_канала_логов_тикетов
DELETED_LOG_CHANNEL_ID=id_канала_логов_удаленных_сообщений
```

### Запуск:
```bash
cd discord-bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

### Настройка панели в Discord:
После запуска бота введите команду:
```
/setup-tickets
```
в канале, где должна отображаться главная панель обращения (например, `#навигация` или `#заявки`).
