import re
import json
import logging
from pathlib import Path
import aiohttp
import config

logger = logging.getLogger("OnyxBot.AIReviewer")

RULES_PATH = Path(__file__).parent / "rules.txt"
RULES_TEXT = RULES_PATH.read_text(encoding="utf-8") if RULES_PATH.exists() else ""

FALLBACK_QUESTIONS = [
    {
        "question": "Какая внутриигровая валюта используется на сервере Onyx?",
        "criteria": "Ары или алмазная руда (пункт 5.1)."
    },
    {
        "question": "Разрешено ли убийство другого игрока без его предварительного согласия вне санкционированных РП-процессов?",
        "criteria": "Запрещено (пункт 6.3). Убийство без согласия считается нарушением."
    },
    {
        "question": "Какие предметы или механизмы запрещено использовать во время войн между городами?",
        "criteria": "Запрещено использовать элитры и визеров (пункт 11.2)."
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

async def discover_available_models(session: aiohttp.ClientSession) -> list[str]:
    discovered = []
    for ver in ["v1beta", "v1"]:
        url = f"https://generativelanguage.googleapis.com/{ver}/models?key={config.GEMINI_API_KEY}"
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    for item in data.get("models", []):
                        methods = item.get("supportedGenerationMethods", [])
                        if "generateContent" in methods:
                            name = item.get("name", "")
                            if name.startswith("models/"):
                                name = name[len("models/"):]
                            if name and name not in discovered:
                                discovered.append(name)
        except Exception:
            pass

    discovered.sort(key=lambda x: (0 if "flash" in x else 1, 0 if "latest" in x else 1))
    return discovered

async def call_gemini(prompt: str, expect_json: bool = True) -> str:
    global CACHED_WORKING_MODEL
    if not config.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY не указан в .env")

    models_to_try = []
    if CACHED_WORKING_MODEL:
        models_to_try.append(CACHED_WORKING_MODEL)
    if config.AI_MODEL_NAME:
        models_to_try.append(config.AI_MODEL_NAME)

    defaults = [
        "gemini-flash-latest",
        "gemini-flash-lite-latest",
        "gemini-3.8-flash",
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash",
        "gemini-pro-latest"
    ]
    for d in defaults:
        if d not in models_to_try:
            models_to_try.append(d)

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ],
        "generationConfig": {
            "temperature": 0.3
        }
    }
    if expect_json:
        payload["generationConfig"]["responseMimeType"] = "application/json"

    last_error = None
    async with aiohttp.ClientSession() as session:
        for model in models_to_try:
            for ver in ["v1beta", "v1"]:
                url = f"https://generativelanguage.googleapis.com/{ver}/models/{model}:generateContent?key={config.GEMINI_API_KEY}"
                try:
                    async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=25)) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            candidates = data.get("candidates", [])
                            if not candidates:
                                raise RuntimeError("Gemini вернул пустой список candidates")
                            parts = candidates[0].get("content", {}).get("parts", [])
                            if not parts:
                                raise RuntimeError("Gemini вернул пустой parts")
                            CACHED_WORKING_MODEL = model
                            return parts[0].get("text", "")
                        elif resp.status == 404:
                            last_error = await resp.text()
                            continue
                        else:
                            err_text = await resp.text()
                            raise RuntimeError(f"Gemini API error {resp.status}: {err_text}")
                except Exception as e:
                    last_error = e

        discovered = await discover_available_models(session)
        logger.info(f"Обнаружены доступные модели в API: {discovered}")
        for model in discovered:
            if model in models_to_try:
                continue
            for ver in ["v1beta", "v1"]:
                url = f"https://generativelanguage.googleapis.com/{ver}/models/{model}:generateContent?key={config.GEMINI_API_KEY}"
                try:
                    async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=25)) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            candidates = data.get("candidates", [])
                            if candidates:
                                parts = candidates[0].get("content", {}).get("parts", [])
                                if parts:
                                    CACHED_WORKING_MODEL = model
                                    logger.info(f"Успешно выбрана рабочая модель: {model}")
                                    return parts[0].get("text", "")
                except Exception:
                    continue

    raise RuntimeError(f"Не удалось получить ответ ни от одной модели Gemini: {last_error}")

async def generate_quiz() -> list[dict]:
    prompt = f"""
Ты — экзаменатор сервера Minecraft 'Onyx'.
На основе приведённых ниже правил сервера составь ровно 3 случайных и понятных контрольных вопроса для нового игрока.
Каждый вопрос должен проверять один конкретный важный пункт правил (например, экономику, разрешённые/запрещённые действия, фермы, войну, территорию или общение).
Вопросы должны быть из разных разделов правил.

Правила сервера:
{RULES_TEXT}

Верни строго валидный JSON в формате списка объектов:
[
  {{
    "question": "Текст вопроса на русском языке?",
    "criteria": "Суть правильного ответа по правилам"
  }},
  {{
    "question": "Второй вопрос?",
    "criteria": "Суть правильного ответа"
  }},
  {{
    "question": "Третий вопрос?",
    "criteria": "Суть правильного ответа"
  }}
]
"""
    try:
        raw_json = await call_gemini(prompt, expect_json=True)
        questions = json.loads(raw_json)
        if isinstance(questions, list) and len(questions) == 3:
            return questions
    except Exception as e:
        logger.error(f"Не удалось сгенерировать вопросы через Gemini: {e}")

    return FALLBACK_QUESTIONS

async def check_player_answer(question: str, criteria: str, player_answer: str) -> tuple[bool, str]:
    prompt = f"""
Ты — проверяющий экзаменатор на сервере Minecraft.
Вопрос кандидату: "{question}"
Критерий правильного ответа (из правил): "{criteria}"
Ответ кандидата: "{player_answer}"

Определи, понял ли игрок суть и правилен ли его ответ. Ответ не обязательно должен быть дословным, главное — верный смысл.
Ответь строго JSON-объектом следующего вида:
{{
  "is_correct": true или false,
  "feedback": "Краткое и вежливое пояснение на русском языке для игрока в 1-2 предложениях"
}}
"""
    try:
        raw_json = await call_gemini(prompt, expect_json=True)
        res = json.loads(raw_json)
        return bool(res.get("is_correct", False)), str(res.get("feedback", ""))
    except Exception as e:
        logger.error(f"Ошибка проверки ответа через Gemini: {e}")
        return False, "Не удалось связаться с сервисом проверки. Попробуйте еще раз или ожидайте модератора."
