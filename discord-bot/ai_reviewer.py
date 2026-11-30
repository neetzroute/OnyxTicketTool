import re
import json
import random
import logging
from pathlib import Path
import aiohttp
import config

logger = logging.getLogger("OnyxBot.AIReviewer")

RULES_PATH = Path(__file__).parent / "rules.txt"
RULES_TEXT = RULES_PATH.read_text(encoding="utf-8") if RULES_PATH.exists() else ""

QUESTION_POOL = [
    {
        "question": "Какая внутриигровая валюта используется на сервере Onyx?",
        "label": "1. Какая валюта на сервере Onyx?",
        "criteria": "Ары или алмазная руда (пункт 5.1 правил). Рубли, доллары, монеты — неверный ответ."
    },
    {
        "question": "Разрешено ли воровство вещей и гриферство чужих построек?",
        "label": "2. Разрешено ли воровство и гриф?",
        "criteria": "Категорически запрещено (нельзя/нет). Ответ 'да' или 'разрешено' — неверный."
    },
    {
        "question": "Разрешено ли использовать читы, X-Ray или стороннее вредоносное ПО?",
        "label": "3. Разрешены ли читы и X-Ray?",
        "criteria": "Запрещено (нельзя/нет). Ответ 'да' или 'можно' — неверный."
    },
    {
        "question": "Через что необходимо получить разрешение у администрации, если вы хотите провести теракт или бунт?",
        "label": "4. Через что согласовывать теракт?",
        "criteria": "Через тикет «Теракт» в Discord / у администрации (пункт 1.5 и раздел 9)."
    },
    {
        "question": "Какое минимальное расстояние в блоках должно быть между приватами игроков?",
        "label": "5. Дистанция между приватами?",
        "criteria": "Не менее 50 блоков (пункт 7.9 правил)."
    },
    {
        "question": "Разрешено ли убивать других игроков без их предварительного согласия вне санкционированных РП-процессов?",
        "label": "6. Разрешено ли убийство без согласия?",
        "criteria": "Запрещено (нельзя/нет). Без согласия убивать запрещено (пункт 6.3)."
    },
    {
        "question": "Имеет ли игрок право на самооборону, если другой игрок первым нанес ему урон?",
        "label": "7. Есть ли право на самооборону?",
        "criteria": "Да, имеет право на самооборону (пункт 6.2 правил)."
    },
    {
        "question": "Какие предметы или механизмы строго запрещено использовать во время войн между городами?",
        "label": "8. Что запрещено в войне городов?",
        "criteria": "Запрещено использовать элитры и визеров (пункт 11.2 правил)."
    },
    {
        "question": "Разрешено ли брать плату с других игроков за использование общественной фермы?",
        "label": "9. Брать плату за фермы разрешено?",
        "criteria": "Запрещено (нельзя/нет). Общественные фермы бесплатны (пункт 3.8 правил)."
    },
    {
        "question": "Разрешено ли строить фермы золота на порталах?",
        "label": "10. Фермы золота на порталах разрешены?",
        "criteria": "Запрещено (нельзя/нет) (пункт 3.8 правил)."
    },
    {
        "question": "Что разрешено использовать в качестве витрины для продажи товаров в магазине?",
        "label": "11. Что служит витриной в магазине?",
        "criteria": "Бочки или сундуки (пункт 5.2 правил)."
    },
    {
        "question": "Разрешено ли продавать внутриигровые товары или услуги за реальные деньги?",
        "label": "12. Продажа товаров за реал разрешена?",
        "criteria": "Запрещено (нельзя/нет) (пункт 1.4 правил)."
    },
    {
        "question": "Разрешено ли использование мультиаккаунтов (твинков) на сервере?",
        "label": "13. Разрешены ли мультиаккаунты?",
        "criteria": "Запрещено (нельзя/нет) (пункт 1.4 правил)."
    },
    {
        "question": "Сколько минимум активных участников требуется для создания официального города или республики?",
        "label": "14. Сколько участников для города?",
        "criteria": "Не менее 3 активных участников (пункт 10.3 правил)."
    },
    {
        "question": "Можно ли называть свое объединение названиями реально существовавших или существующих государств?",
        "label": "15. Реальные названия стран разрешены?",
        "criteria": "Запрещено (нельзя/нет) (пункт 10.11 правил)."
    },
    {
        "question": "Какое расстояние в чанках рекомендуется держать между фермами для хорошего спавн-рейта?",
        "label": "16. Дистанция между фермами (в чанках)?",
        "criteria": "10 чанков (пункт 3.3 правил)."
    },
    {
        "question": "С кем обязательно согласовывать крупное изменение ландшафта (реки, горы, мосты)?",
        "label": "17. С кем согласовывать терраформинг?",
        "criteria": "С соседями / соседними игроками (пункт 7.8 правил)."
    },
    {
        "question": "Чем обязательно должна быть оснащена каждая ферма рейдов?",
        "label": "18. Чем оснащается ферма рейдов?",
        "criteria": "Функционалом сжигания излишков лута (пункт 3.4 правил)."
    }
]

def extract_age(text: str) -> int | None:
    text = text.strip()
    match = re.search(r'\b(\d{1,2})\b', text)
    if match:
        try:
            val = int(match.group(1))
            if 5 <= val <= 99:
                return val
        except ValueError:
            pass
    return None

def fast_polarity_check(criteria: str, player_answer: str) -> tuple[bool, str] | None:
    cleaned = re.sub(r"[^\w\s]", "", player_answer.lower()).strip()
    is_negation_criteria = any(w in criteria.lower() for w in ["запрещено", "нельзя", "неверный"]) and not criteria.lower().startswith("да")
    is_positive_criteria = criteria.lower().startswith("да")

    yes_words = {"да", "разрешено", "можно", "da", "yes", "ага", "угу", "конечно"}
    no_words = {"нет", "нельзя", "запрещено", "net", "no", "неа"}

    if cleaned in yes_words:
        if is_negation_criteria:
            return False, "По правилам сервера это строго запрещено!"
        elif is_positive_criteria:
            return True, "Верно, это разрешено правилами сервера."

    if cleaned in no_words:
        if is_negation_criteria:
            return True, "Верно, это запрещено правилами сервера."
        elif is_positive_criteria:
            return False, "По правилам сервера это разрешено!"

    return None

CACHED_WORKING_MODEL = None

async def call_gemini(prompt: str, expect_json: bool = True) -> str:
    global CACHED_WORKING_MODEL
    if not config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY не указан в .env")

    model = CACHED_WORKING_MODEL or config.AI_MODEL_NAME or "gemini-flash-latest"

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.2
        }
    }
    if expect_json:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    async with aiohttp.ClientSession() as session:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={config.GEMINI_API_KEY}"
        try:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    candidates = data.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            CACHED_WORKING_MODEL = model
                            return parts[0].get("text", "")
        except Exception:
            pass

        fallback_models = ["gemini-flash-latest", "gemini-flash-lite-latest", "gemini-3.8-flash"]
        for fb_model in fallback_models:
            if fb_model == model:
                continue
            for ver in ["v1beta", "v1"]:
                fb_url = f"https://generativelanguage.googleapis.com/{ver}/models/{fb_model}:generateContent?key={config.GEMINI_API_KEY}"
                try:
                    async with session.post(fb_url, json=payload, timeout=aiohttp.ClientTimeout(total=6)) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            candidates = data.get("candidates", [])
                            if candidates:
                                parts = candidates[0].get("content", {}).get("parts", [])
                                if parts:
                                    CACHED_WORKING_MODEL = fb_model
                                    return parts[0].get("text", "")
                except Exception:
                    continue

    raise RuntimeError("Не удалось получить ответ от Gemini API")

async def generate_quiz() -> list[dict]:
    return random.sample(QUESTION_POOL, 3)

async def check_player_answer(question: str, criteria: str, player_answer: str) -> tuple[bool, str]:
    pre = fast_polarity_check(criteria, player_answer)
    if pre is not None:
        return pre

    prompt = f"""
Ты — объективный экзаменатор на сервере Minecraft Onyx.
Твоя задача — проверить, согласуется ли ответ кандидата с правилами сервера.

Вопрос: "{question}"
Критерий правильного ответа: "{criteria}"
Ответ кандидата: "{player_answer}"

ПРАВИЛА ОЦЕНКИ:
1. ПОЛЯРНОСТЬ И СМЫСЛ:
   - Если по правилам действие ЗАПРЕЩЕНО (нельзя/нет), а кандидат ответил "да", "можно", "разрешено" — это ГРУБАЯ ОШИБКА, ставь is_correct: false!
   - Если по правилам действие РАЗРЕШЕНО (да/можно), а кандидат ответил "нет", "нельзя" — ставь is_correct: false!
   - Если вопрос требует конкретного значения (число, валюта, термин), ответ должен содержать правильное значение.
2. ЛОЯЛЬНОСТЬ К ФОРМАТУ:
   - Если смысл верный (например, кандидат ответил "нет" на вопрос о запрете воровства), ставь is_correct: true.
   - Не требуй длинных предложений. Короткие ответы ("нет", "запрещено", "ары", "50", "тикет") принимаются.
   - Опечатки и сленг допустимы, если понятен правильный смысл.
3. ПРЯМЫЕ ПРОТИВОРЕЧИЯ:
   - Любое одобрение воровства, читов, грифа или неверная валюта — это строго is_correct: false.

Ответь строго JSON-объектом:
{{
  "is_correct": true или false,
  "feedback": "Краткое пояснение для кандидата в 1 предложение"
}}
"""
    try:
        raw_json = await call_gemini(prompt, expect_json=True)
        res = json.loads(raw_json)
        return bool(res.get("is_correct", False)), str(res.get("feedback", ""))
    except Exception as e:
        logger.error(f"Ошибка проверки ответа через Gemini: {e}")
        return False, "Не удалось связаться с сервисом проверки. Попробуйте еще раз или ожидайте модератора."
