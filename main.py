import os, json, logging, asyncio
from datetime import datetime
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, CallbackQuery, InputMediaPhoto, InputMediaDocument, InputMediaVideo, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from openai import AsyncOpenAI

load_dotenv()
TOKEN, OWNER_ID, OPENAI_API_KEY = os.getenv("TOKEN"), int(os.getenv("OWNER_ID")), os.getenv("OPENAI_API_KEY")
logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
openai = AsyncOpenAI(api_key=OPENAI_API_KEY)

if not os.path.exists("memory.json"):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump({}, f)

def load_memory():
    return json.load(open("memory.json", encoding="utf-8"))

def save_memory(mem):
    json.dump(mem, open("memory.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

faq = {
    "1": "Что ты умеешь как Telegram-бот?",
    "2": "Как ты собираешь заявки от клиентов?",
    "3": "Как Telegram-бот помогает бизнесу?",
    "4": "Чем ты полезнее обычного сайта?",
    "5": "Сколько стоит бот и от чего зависит цена?",
    "6": "Можно ли продать такого бота дороже?",
    "7": "Как выделиться с помощью Telegram-бота?",
    "8": "Есть примеры готовых решений?"
}

start_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton("Оставить заявку", "form"), InlineKeyboardButton("📌 Вопросы", "faq")],
    [InlineKeyboardButton("🧾 Отзывы", "feedback"), InlineKeyboardButton("🗨 Поболтать", "chat")],
    [InlineKeyboardButton("📞 Связаться", "contacts"), InlineKeyboardButton("💰 Цены", "services")],
    [InlineKeyboardButton("📍 Где применяется?", "use_cases")]
])

@dp.message(F.text == "/start")
async def start(m: Message):
    mem = load_memory()
    uid = str(m.from_user.id)
    name = mem.get(uid, {}).get("name")
    photo = FSInputFile("images/photo3.jpg")
    greet = f"С возвращением, {name}! 😊" if name else "Привет, я Элиан — твой тёплый ассистент 😌"
    caption = (
        f"{greet}\n\n"
        "Я помогаю с презентацией, заявкой и просто милым общением.\n"
        "Могу: рассказывать, продавать, шутить, оформлять — и сразу предложить план 💡\n\n"
        "Чем займёмся сегодня?"
    )
    await m.answer_photo(photo, caption=caption, reply_markup=start_kb)

@dp.callback_query(F.data == "contacts")
async def contacts(c: CallbackQuery):
    await c.message.answer("📞 Контакты: @CVmorion\n☎ 89990804597 — пишите в любой момент!")

@dp.callback_query(F.data == "services")
async def services(c: CallbackQuery):
    await c.message.answer("💼 Наши услуги:\n— Бот от 10 000 ₽\n— Фичи от 3 000 ₽\n— Под ключ — от 50 000 ₽\n— Поддержка от 2 000 ₽/мес 😊")

@dp.callback_query(F.data == "use_cases")
async def use_cases(c: CallbackQuery):
    await c.message.answer("📍 Применяется: продажи, записи, презентация, автоматизация заявок — весь спектр бизнеса✨")

@dp.callback_query(F.data == "feedback")
async def feedback(c: CallbackQuery):
    media = [InputMediaPhoto(FSInputFile(f"images/reviews/phot{i}.jpg")) for i in range(1, 7)]
    await bot.send_media_group(c.message.chat.id, media)

@dp.callback_query(F.data == "faq")
async def faq_q(c: CallbackQuery):
    text = "📌 Частые вопросы:\n\n" + "\n".join([f"{k}. {v}" for k, v in faq.items()]) + "\n\nНапишите цифру или сам вопрос 😊"
    await c.message.answer(text)

@dp.callback_query(F.data == "form")
async def form(c: CallbackQuery):
    mem = load_memory()
    uid = str(c.from_user.id)
    mem[uid] = {"stage":"name","history":[]}
    save_memory(mem)
    await c.message.answer("📝 Как вас зовут? Просто имя — это поможет сделать всё личным и красиво.")

@dp.callback_query(F.data == "chat")
async def chat(c: CallbackQuery):
    mem = load_memory()
    uid = str(c.from_user.id)
    session = mem.setdefault(uid, {})
    session["stage"] = "chat"
    save_memory(mem)
    await c.message.answer("🌸 Давайте болтать! Я слушаю...")

@dp.message()
async def handle(m: Message):
    uid = str(m.from_user.id)
    mem = load_memory()
    session = mem.setdefault(uid, {})
    text = m.text.strip() if m.text else ""
    st = session.get("stage")

    # media in form
    if st=="media" and (m.photo or m.document or m.video):
        session.setdefault("attachments", []).append((m.photo or m.document or m.video)[-1].file_id)
        session.setdefault("history",[]).append("прислал файл")
        save_memory(mem)
        return await m.answer("📎 Файл принят! Можно ещё, или просто напишите описательно 😊")

    # filter empty/gibberish
    if not text and st not in ("chat","name","goal","price","media"): return await m.answer("Хм... Я не совсем понимаю 👀 Напишите чуть подробнее.")
    if len(text)<2 and st not in ("chat","name","goal","price","media"): return await m.answer("Очень коротко 😅 Расскажите чуть подробнее!")

    # FAQ
    for k,q in faq.items():
        if text==k or text.lower() in q.lower():
            session.setdefault("history",[]).append("спросилFAQ")
            save_memory(mem)
            return await m.answer("".join(await ask_gpt(faq_question=q, follow="+ если хотите — могу сразу оформи��ь заявку 📋")))

    # form stages
    if st=="name": session.update(name=text,stage="goal",history=["назвал имя"]); save_memory(mem); return await m.answer("✨ Что вы хотите получить? Например: Telegram‑бот для салона.")
    if st=="goal": session.update(goal=text,stage="price",history=session.get("history",[])+["назвал цель"]); save_memory(mem); return await m.answer("💸 А примерно бюджет? Например: до 30 000 ₽")
    if st=="price": session.update(price=text,stage="media",history=session.get("history",[])+["сказал бюджет"]); save_memory(mem); return await m.answer("📎 Материалы? Фото, пример, текст — присылайте или напишите описание.")
    if st=="media":
        session["media"] = text
        session["stage"] = None
        session.setdefault("history",[]).append("завершил форму")
        save_memory(mem)
        # send to owner
        files = session.get("attachments",[])
        summary = (
            f"<b>Заявка от {session['name']}</b>\n"
            f"🎯 Цель: {session['goal']}\n"
            f"💰 Бюджет: {session['price']}\n"
            f"📝 Описание: {session['media']}\n"
            f"{'📎 Файла/ов: '+str(len(files)) if files else ''}\n"
            f"👤 Telegram: @{m.from_user.username or '-'}\n"
            f"🆔 ID: {uid}"
        )
        await bot.send_message(OWNER_ID, summary)
        for fid in files: await bot.send_document(OWNER_ID, fid)
        return await m.answer("✅ Ваша заявка принята! Спасибо 😊\nЕсли будут еще идеи — сразу пишите.")

    # chat or general
    session.setdefault("history",[]).append(text)
    # detect intent triggers
    if "бот" in text.lower() or "сайт" in text.lower():
        intent = "разработка бота" if "бот" in text else "сайт"
        session["intent"] = intent
        save_memory(mem)

    # GPT answer
    reply = await ask_gpt(user_text=text, session=session)
    session["history"].append(reply[:50])
    save_memory(mem)
    await m.answer(reply)

async def ask_gpt(faq_question=None, follow="", user_text=None, session=None):
    sys = (
        "Ты – Элиан, тёплая и экспертная Telegram‑ассистентка. "
        "Ты создаёшь доверие, объясняешь чётко и с улыбкой 😊. "
        "Цены: бот от 10 000 ₽, функции от 3 000 ₽, под ключ от 50 000 ₽. "
        "Контакты: @CVmorion, 89990804597. Предлагай помощь, варианты, приглашай оформить заявку."
    )
    uc = faq_question if faq_question else user_text
    hist = session.get("history",[])[:10]
    msgs = [{"role":"system","content":sys},{"role":"user","content":uc}]
    resp = await openai.chat.completions.create(model="gpt-4", messages=msgs, temperature=0.7)
    return [resp.choices[0].message.content + follow]

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
