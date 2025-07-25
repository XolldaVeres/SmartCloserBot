import os, json, asyncio, re
from datetime import datetime, timedelta
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

import gspread, openai, pytz

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GOOGLE_SHEET_URL = os.getenv("GOOGLE_SHEET_URL")
CREDENTIALS_JSON = json.loads(os.getenv("CREDENTIALS_JSON"))

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY
client = gspread.service_account_from_dict(CREDENTIALS_JSON)
sheet = client.open_by_url(GOOGLE_SHEET_URL)

sheet_app = sheet.worksheet("Заявки")
sheet_memory = sheet.worksheet("Память")
sheet_schedule = sheet.worksheet("Расписание")
sheet_chat = sheet.worksheet("Чат")

TZ = pytz.timezone("Asia/Almaty")
class Form(StatesGroup):
    name = State()
    niche = State()
    goal = State()
    traffic = State()
    budget = State()
    contact = State()

def extract_fields_from_text(text: str) -> dict:
    fields = {}

    patterns = {
        "name": r"(?:меня\s+зовут|я\s+)([А-ЯЁA-Z][а-яёa-z]+)",
        "niche": r"(занимаюсь|работаю|из|по нише)\s+([а-яёa-zA-Z\s\-]+)",
        "goal": r"(хочу|ищу|нужно|интересует).{0,20}(бот|автоматизац|ассистент)",
        "traffic": r"(трафик|инст|instagram|вк|таргет|контекст|seo|реклама)",
        "budget": r"(?:бюджет|до|в районе|около)\s*(\d{2,6})",
        "contact": r"(@[\w\d_]{4,}|\+7\d{10}|\d{10}|[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)"
    }

    for key, pattern in patterns.items():
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            fields[key] = match.group(1) if key != "budget" else match.group(2)

    return fields

def update_client_memory(user_id: str, data: dict):
    memory = sheet_memory.get_all_values()
    headers = memory[0]
    rows = memory[1:]
    found = False

    for i, row in enumerate(rows):
        if row[0] == user_id:
            for key, value in data.items():
                if key in headers:
                    idx = headers.index(key)
                    row[idx] = value
            sheet_memory.update([row], f"A{i+2}")
            found = True
            break

    if not found:
        new_row = [user_id] + [data.get(h, "") for h in headers[1:]]
        sheet_memory.append_row(new_row)
@router.message(F.text)
async def free_chat(msg: Message, state: FSMContext):
    user_id = str(msg.from_user.id)
    text = msg.text.strip()

    # 💾 История чата
    sheet_chat.append_row([msg.date.isoformat(), msg.from_user.username, user_id, text])

    # 🧠 Память клиента
    memory_data = sheet_memory.get_all_values()
    headers = memory_data[0]
    rows = memory_data[1:]
    context = {}
    for row in rows:
        if row[0] == user_id:
            context = dict(zip(headers, row))
            break

    # 💬 Последние сообщения
    chat_records = sheet_chat.get_all_values()
    user_history = [
        {"role": "user", "content": row[3]}
        for row in chat_records if row[2] == user_id
    ][-5:]

    intro = (
        "Ты — профессиональный AI-ассистент, который помогает выбрать и заказать Telegram-бота. "
        "Отвечай живо, по делу, дружелюбно. Уточняй детали. Вспоминай контекст. "
        "Подводи к заявке или покупке. Не повторяй одно и то же."
    )

    prompt = [{"role": "system", "content": intro}]
    if context:
        remembered = ", ".join([f"{k}: {v}" for k, v in context.items() if v])
        prompt.append({"role": "system", "content": f"Контекст клиента: {remembered}"})
    prompt += user_history
    prompt.append({"role": "user", "content": text})

    response = openai.ChatCompletion.create(
        model="gpt-4o",
        messages=prompt,
        temperature=0.6,
        max_tokens=400
    )
    reply = response.choices[0].message.content.strip()

    # 🧠 Сохраняем, если нашлось что-то новое
    extracted = extract_fields_from_text(text)
    if extracted:
        update_client_memory(user_id, extracted)

    # 📌 Вставка ранее сохранённой цели
    remembered_line = ""
    if context.get("goal"):
        remembered_line = f"😉 Кстати, вы писали, что хотите: <b>{context['goal']}</b>\n\n"

    await msg.answer(f"{remembered_line}{reply}", parse_mode="HTML")
if __name__ == "__main__":
    import logging
    from aiogram import asyncio

    logging.basicConfig(level=logging.INFO)

    async def main():
        try:
            print("🤖 Бот запущен")
            await dp.start_polling(bot)
        except Exception as e:
            print(f"❌ Ошибка при запуске: {e}")

    asyncio.run(main())
