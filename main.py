import os
import json
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, InputMediaPhoto, FSInputFile
from aiogram.utils.keyboard import InlineKeyboardBuilder
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()
client = OpenAI(api_key=OPENAI_API_KEY)

# Путь к памяти
MEMORY_PATH = "memory.json"

def get_user_memory(user_id):
    try:
        with open(MEMORY_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data.get(str(user_id), {})
    except:
        return {}

def update_user_memory(user_id, key, value):
    try:
        with open(MEMORY_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
    except:
        data = {}
    user_data = data.get(str(user_id), {})
    user_data[key] = value
    data[str(user_id)] = user_data
    with open(MEMORY_PATH, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

@dp.message(F.text == "/start")
async def start(message: Message):
    builder = InlineKeyboardBuilder()
    builder.button(text="📸 Фото", callback_data="photo")
    builder.button(text="💬 Частые вопросы", callback_data="help")
    builder.button(text="📝 Отзывы", callback_data="feedback")
    builder.button(text="📞 Контакты", callback_data="contacts")
    builder.button(text="✍️ Оставить заявку", callback_data="form")
    await message.answer_photo(
        types.FSInputFile("images/photo1.jpg"),
        caption="<b>Элиан</b> — Telegram-ассистент\n\n"
                "🎯 Отвечаю на вопросы\n"
                "🤖 Продаю, как человек\n"
                "📩 Собираю заявки\n"
                "📊 Экономлю время и деньги\n\n"
                "👇 Выберите, что вас интересует:",
        reply_markup=builder.as_markup()
    )

@dp.callback_query(F.data == "photo")
async def photo(call: CallbackQuery):
    folder = "images"
    photos = [
        InputMediaPhoto(media=FSInputFile(f"{folder}/{file}"))
        for file in os.listdir(folder)
        if file.endswith((".jpg", ".png"))
    ]
    if photos:
        await bot.send_media_group(call.message.chat.id, media=photos)
    else:
        await call.message.answer("Фото пока нет.")
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call: CallbackQuery):
    await call.message.answer("📱 Telegram: @your_manager\n📞 Номер: 89990804597")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call: CallbackQuery):
    try:
        folder = "images/reviews"
        photos = [
            InputMediaPhoto(media=FSInputFile(f"{folder}/{f}"))
            for f in os.listdir(folder)
            if f.endswith((".jpg", ".png"))
        ]
        if photos:
            await bot.send_media_group(call.message.chat.id, media=photos)
        else:
            await call.message.answer("Пока нет отзывов, но скоро добавим 📝")
    except:
        await call.message.answer("Пока нет отзывов, но скоро добавим 📝")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call: CallbackQuery):
    await call.message.answer("🧠 Если что-то неясно — я помогу! Просто напишите.")
    await call.answer()

# Заявка
form_data = {}

@dp.callback_query(F.data == "form")
async def form(call: CallbackQuery):
    form_data[call.from_user.id] = {}
    await call.message.answer("📝 Как вас зовут?")
    await call.answer()

@dp.message(lambda m: m.from_user.id in form_data and "name" not in form_data[m.from_user.id])
async def form_name(message: Message):
    form_data[message.from_user.id]["name"] = message.text
    await message.answer("📌 Чем вы занимаетесь?")
    
@dp.message(lambda m: m.from_user.id in form_data and "business" not in form_data[m.from_user.id])
async def form_business(message: Message):
    form_data[message.from_user.id]["business"] = message.text
    await message.answer("🧠 Какие функции важны? (чат, CRM, кнопки...)")

@dp.message(lambda m: m.from_user.id in form_data and "goals" not in form_data[m.from_user.id])
async def form_goals(message: Message):
    form_data[message.from_user.id]["goals"] = message.text
    await message.answer("📞 Как с вами связаться? (номер, телеграм, почта)")

@dp.message(lambda m: m.from_user.id in form_data and "contacts" not in form_data[m.from_user.id])
async def form_contacts(message: Message):
    form_data[message.from_user.id]["contacts"] = message.text
    photos = message.photo
    text = (
        "💡 Спасибо! Всё передано. С вами свяжутся в ближайшее время\n\n"
        f"<b>Новая заявка:</b>\n"
        f"Name: {form_data[message.from_user.id]['name']}\n"
        f"Business: {form_data[message.from_user.id]['business']}\n"
        f"Goals: {form_data[message.from_user.id]['goals']}\n"
        f"Contacts: {form_data[message.from_user.id]['contacts']}"
    )
    await message.answer(text)
    await bot.send_message(OWNER_ID, text)
    if photos:
        if len(photos) == 1:
            await bot.send_photo(OWNER_ID, photo=photos[-1].file_id)
        else:
            media = [InputMediaPhoto(media=p.file_id) for p in photos]
            await bot.send_media_group(OWNER_ID, media=media)
    del form_data[message.from_user.id]

# Память + AI
@dp.message()
async def process_ai(message: Message):
    memory = get_user_memory(message.from_user.id)
    name = memory.get("name") or message.from_user.first_name
    update_user_memory(message.from_user.id, "name", name)

    prompt = (
        f"Ты — Элиан, Telegram-ассистентка. Пиши в женском роде: рада, готова, помогу. "
        f"Будь живой, дружелюбной и говори с уважением.\n\n"
        f"Имя собеседника: {name}.\n"
        f"Ответ до 300 символов. Немного иронии или поддержки приветствуется.\n\n"
        f"Сообщение: {message.text}"
    )

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150
        )
        answer = response.choices[0].message.content.strip()
        await message.answer(answer)
    except Exception as e:
        await message.answer("Что-то пошло не так... Попробуйте позже.")
        print("OpenAI error:", e)

if __name__ == "__main__":
    dp.run_polling(bot)
