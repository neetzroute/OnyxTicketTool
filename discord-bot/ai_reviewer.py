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
        "criteria": "Ары или алмазная руда (пункт 5.1 правил)."
    },
    {
        "question": "Разрешено ли воровство вещей и гриферство чужих построек?",
        "criteria": "Категорически запрещено в любом виде (пункт 1.4 правил)."
    },
    {
        "question": "Разрешено ли использовать читы, X-Ray или стороннее вредоносное ПО?",
        "criteria": "Запрещено (пункт 1.4 правил)."
    },
    {
        "question": "Через что необходимо получить разрешение у администрации, если вы хотите провести теракт или бунт?",
        "criteria": "Через тикет «Теракт» в Discord / у администрации (пункт 1.5 и раздел 9)."
    },
    {
        "question": "Какое минимальное расстояние в блоках должно быть между приватами игроков?",
        "criteria": "Не менее 50 блоков (пункт 7.9 правил)."
    },
    {
        "question": "Разрешено ли убивать других игроков без их предварительного согласия вне санкционированных РП-процессов?",
        "criteria": "Запрещено. Убийство без согласия считается нарушением (пункт 6.3)."
    },
    {
        "question": "Имеет ли игрок право на самооборону, если другой игрок первым нанес ему урон?",
        "criteria": "Да, имеет право на самооборону (пункт 6.2 правил)."
    },
    {
        "question": "Какие предметы или механизмы строго запрещено использовать во время войн между городами?",
        "criteria": "Запрещено использовать элитры и визеров (пункт 11.2 правил)."
    },
    {
        "question": "Разрешено ли брать плату с других игроков за использование общественной фермы?",
        "criteria": "Нет, запрещено. Общественные фермы бесплатны (пункт 3.8 правил)."
    },
    {
        "question": "Разрешено ли строить фермы золота на порталах?",
        "criteria": "Запрещено (пункт 3.8 правил)."
    },
    {
        "question": "Что разрешено использовать в качестве витрины для продажи товаров в магазине?",
        "criteria": "Бочки или сундуки (пункт 5.2 правил)."
    },
    {
        "question": "Разрешено ли продавать внутриигровые товары или услуги за реальные деньги?",
        "criteria": "Запрещено (пункт 1.4 правил)."
    },
    {
        "question": "Разрешено ли использование мультиаккаунтов (твинков) на сервере?",
        "criteria": "Запрещено (пункт 1.4 правил)."
    },
    {
        "question": "Сколько минимум активных участников требуется для создания официального города или республики?",
        "criteria": "Не менее 3 активных участников (пункт 10.3 правил)."
    },
    {
        "question": "Можно ли называть свое объединение названиями реально существовавших или существующих государств?",
        "criteria": "Запрещено (пункт 10.11 правил)."
    },
    {
        "question": "Какое расстояние в чанках рекомендуется держать между фермами для хорошего спавн-рейта?",
        "criteria": "10 чанков (пункт 3.3 правил)."
    },
    {
        "question": "С кем обязательно согласовывать крупное изменение ландшафта (реки, горы, мосты)?",
        "criteria": "С соседями / соседними игроками (пункт 7.8 правил)."
    },
    {
        "question": "Чем обязательно должна быть оснащена каждая ферма рейдов?",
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
    prompt = f"""
Ты — лояльный и доброжелательный модератор на сервере Minecraft.
Твоя цель — проверить, понимает ли игрок основы правил, а не завалить его.

Вопрос: "{question}"
Правильная суть ответа: "{criteria}"
Ответ игрока: "{player_answer}"

ПРАВИЛА ОЦЕНКИ:
1. Оценивай ЛОЯЛЬНО. Игрок НЕ должен писать развернутое сочинение или цитировать правила дословно.
2. Если игрок назвал ключевое слово (например, "ары", "нельзя", "запрещено", "тикет", "лицензия", "война", "50") или передал верный смысл хотя бы частично — ОБЯЗАТЕЛЬНО СТАВЬ is_correct: true.
3. Не придирайся к грамматике, опечаткам, краткости или пропущенным деталям. Если игрок ответил в правильную сторону — это успех.
4. Ставь is_correct: false ТОЛЬКО если ответ явно противоречит правилам или игрок написал бессмыслицу / не по теме.

Ответь строго JSON-объектом:
{{
  "is_correct": true или false,
  "feedback": "Краткая и позитивная фраза для игрока на 1 предложение"
}}
"""
    try:
        raw_json = await call_gemini(prompt, expect_json=True)
        res = json.loads(raw_json)
        return bool(res.get("is_correct", False)), str(res.get("feedback", ""))
    except Exception as e:
        logger.error(f"Ошибка проверки ответа через Gemini: {e}")
        return False, "Не удалось связаться с сервисом проверки. Попробуйте еще раз или ожидайте модератора."
