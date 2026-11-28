# 🎮 Onyx Whitelist & Ticket System (Supabase Edition)

Полноценная модульная система из двух связанных компонентов для ванильного Minecraft-сервера (**Paper / Purpur 1.21.x**) и сообщества в **Discord**:

1. **`minecraft-plugin` (Onyx)** — умный плагин белого списка на Java 21 под Paper API. Работает напрямую с облачной базой данных **Supabase** по защищенному HTTPS REST API, кэширует ники в памяти, блокирует вход неавторизованным игрокам и автоматически кикает онлайн-игроков при отзыве вайтлиста.
2. **`discord-bot`** — тикет-бот на Python 3.11+ (`discord.py` 2.3+, `aiohttp`, `aiosqlite`) с интеграцией в Supabase, интерактивными модальными окнами (`Modal`), персистентными кнопками, защитой от спама, автоматическим удалением каналов и аудитом удаленных сообщений.
3. **Автоматическая синхронизация вайтлиста:**
   - При одобрении заявки никнейм и Discord ID записываются в Supabase, игроку выдается роль.
   - Если игрок **выходит с Discord-сервера** (кик, бан, сам ливнул) или у него **снимается роль вайтлиста**, бот автоматически деактивирует его статус в Supabase (`is_active = false`).
   - Сервер Minecraft каждые 30 секунд (настраивается) опрашивает Supabase: если игрок онлайн, плагин **моментально кикает его с сервера**!

---

## ⚡ Шаг 1: Настройка базы данных Supabase (2 минуты)

1. Зарегистрируйтесь на [supabase.com](https://supabase.com/) и создайте новый бесплатный проект.
2. В левом меню откройте вкладку **SQL Editor** -> нажмите **New query**.
3. Вставьте и выполните (нажмите кнопку **Run**) скрипт:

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

-- Выдача прав ролям API на чтение и запись
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT ALL ON TABLE public.whitelist TO anon, authenticated, service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated, service_role;

ALTER TABLE public.whitelist DISABLE ROW LEVEL SECURITY;
```

4. Перейдите в **Project Settings -> API** и скопируйте:
   - **Project URL** (например: `https://abcdefghijklm.supabase.co`)
   - **API Key** (`anon` или `service_role`).

---

## 🔌 Шаг 2: Установка плагина `Onyx` на сервер Minecraft

### Установка:
1. Скопируйте готовый файл `minecraft-plugin/target/Onyx-1.0.0.jar` в папку `plugins/` вашего сервера.
2. Перезагрузите сервер или запустите его, чтобы сгенерировался файл `plugins/Onyx/config.yml`.
3. Откройте `plugins/Onyx/config.yml` и укажите данные Supabase:

```yaml
supabase:
  url: "https://your-project-id.supabase.co"
  api-key: "your-supabase-anon-or-service-role-key"
  table: "whitelist"
  sync-interval-seconds: 30

settings:
  case-insensitive: true
  debug: false

messages:
  prefix: "&8[&bOnyx&8] "
  not-whitelisted: "&c&lВЫ НЕ В БЕЛОМ СПИСКЕ!\n\n&7Ваш игровой никнейм отсутствует в вайтлисте сервера.\n&7Подать заявку на проходку можно в нашем Discord: &bdiscord.gg/your_server"
  kick-revoked: "&c&lДОСТУП ОТОЗВАН!\n\n&7Вы были исключены из белого списка сервера,\n&7так как покинули наш Discord-сервер или у вас была снята роль."
  reload-success: "&aКонфигурация и белый список успешно синхронизированы! &7(В вайтлисте: &e%count%&7 игроков)"
  reload-failed: "&cОшибка синхронизации с Supabase! Проверьте настройки в config.yml и консоль сервера."
```
4. Сохраните файл и выполните команду в консоли: `/onyx reload` (или `/owl reload`).

### Команды плагина:
* `/onyx reload` (алиасы: `/owl`, `/wl`) — перезагрузить конфиг и синхронизировать список игроков.
* `/onyx list` — посмотреть список всех активных игроков в белом списке.
* `/onyx check <ник>` — проверить конкретный никнейм.

---

## 🤖 Шаг 3: Настройка и запуск Discord-бота

### Настройка `.env`:
В папке `discord-bot/` отредактируйте файл `.env`:
```env
DISCORD_TOKEN=ваш_токен_бота
GUILD_ID=ваш_id_сервера

# Категории каналов для тикетов
CATEGORY_APP_ID=id_категории_заявок
CATEGORY_SUPPORT_ID=id_категории_поддержки
CATEGORY_TERROR_ID=id_категории_терактов

# Роли
ROLE_APP_PING_ID=id_роли_кураторов_заявок
ROLE_SUPPORT_PING_ID=id_роли_хелперов
ROLE_TERROR_PING_ID=id_роли_модераторов_терактов
ROLE_WHITELIST_ID=id_роли_игрока_с_вайтлистом

# Подключение к Supabase (те же данные, что и в плагине!)
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-supabase-anon-or-service-role-key
SUPABASE_TABLE=whitelist

# Логирование
ENABLE_LOGS=true
LOG_CHANNEL_ID=id_канала_для_логов
DELETED_LOG_CHANNEL_ID=
```

### Запуск:
```bash
cd discord-bot
source venv/bin/activate # или python3 main.py
python3 main.py
```
После запуска выполните команду `/setup-tickets` в нужном канале Discord, чтобы создать панель подачи заявок.
