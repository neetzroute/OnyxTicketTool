-- ==============================================================================
--         Onyx Whitelist — Полный SQL скрипт для настройки Supabase
-- ==============================================================================
-- Откройте ваш проект в Supabase -> Вкладка "SQL Editor" -> Вставьте и выполните (Run)
-- ==============================================================================

-- 1. Создание таблицы вайтлиста
CREATE TABLE IF NOT EXISTS public.whitelist (
    id BIGSERIAL PRIMARY KEY,
    discord_id TEXT NOT NULL UNIQUE,
    nickname TEXT NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Индексы для мгновенного поиска
CREATE INDEX IF NOT EXISTS idx_whitelist_nickname ON public.whitelist (LOWER(nickname));
CREATE INDEX IF NOT EXISTS idx_whitelist_discord_id ON public.whitelist (discord_id);
CREATE INDEX IF NOT EXISTS idx_whitelist_active ON public.whitelist (is_active);

-- 3. Выдача полных прав ролям API (anon, authenticated, service_role)
GRANT USAGE ON SCHEMA public TO anon, authenticated, service_role;
GRANT ALL ON TABLE public.whitelist TO anon, authenticated, service_role;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated, service_role;

-- 4. Отключение RLS или создание политики полного доступа
ALTER TABLE public.whitelist DISABLE ROW LEVEL SECURITY;
