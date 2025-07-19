from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types.input_file import FSInputFile
import asyncio, os, json
from openai import AsyncOpenAI
from dotenv import load_dotenv
from keyboards import menu_keyboard, cancel_keyboard
from texts import faq_data, request_phrases

load_dotenv()

bot = Bot(token=os.getenv("TOKEN"), parse_mode=ParseMode.HTML)
dp = Dispatcher()
openai_client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
OWNER_ID = int(os.getenv("OWNER_ID"))


def load_memory():
    if not os.path.exists("memory.json"):
        return {}
    with open("memory.json", "r", encoding="utf-8") as f:
        return json.load(f)

def save_memory(data):
    with open("memory.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


@dp.message(CommandStart())
async def start(message: Message):
    memory = load_memory()
    user_id = str(message.from_user.id)
    session = memory.get(user_id, {})
    session["stage"] = None
    memory[user_id] = session
    save_memory(memory)

    photo = FSInputFile("images/photo3.jpg")
    caption = (
        "Добро пожаловать, босс 😎\n\n"
        "Я Элиан — Telegram-ассистентка. Готова помочь с презентацией, заявкой или просто поболтать\n\n"
        "Я умею:\n"
        "— вести диалог с интересом и уважением 🧠\n"
        "— отвечать на любые вопросы клиента 💬\n"
        "— собирать заявку по шаблону 📋\n"
        "— работать без выходных и пауз ⏰\n"
        "— выглядеть как элитный продукт 🧬\n"
        "— усиливать доверие к вам и вашим услугам 🌟\n"
        "— и просто приятно удивлять 😌\n\n"
        "Я уже помогала создать таких ботов, как: @DetailingShowroomBot, @santafe2025_bot\n\n"
        "Чтобы начать — нажмите кнопку ниже. Я вас жду 🌷"
    )
    await message.answer_photo(photo, caption=caption, reply_markup=menu_keyboard)


@dp.callback_query(F.data == "faq")
async def faq_handler(callback: CallbackQuery):
    text = "Часто задаваемые вопросы:\n\n"
    for key, question in faq_data.items():
        text += f"{key}. {question}\n"
    text += "\nНапишите цифру или сам вопрос — я с радостью отвечу 💕"
    await callback.message.answer(text)

@dp.callback_query(F.data == "feedback")
async def feedback_handler(callback: CallbackQuery):
    photos = [FSInputFile(f"images/reviews/phot{i}.jpg") for i in range(1, 7)]
    media = [InputMediaPhoto(media=photo) for photo in photos]
    await bot.send_media_group(callback.message.chat.id, media)

@dp.callback_query(F.data == "services")
async def services_handler(callback: CallbackQuery):
    await callback.message.answer("💼 Услуги и цены:\n\n— Telegram-бот ассистент: от 10 000 ₽\n— Индивидуальные функции: от 3 000 ₽\n— Под ключ: от 50 000 ₽ в зависимости от задач\n— Поддержка: от 2 000 ₽ в месяц")

@dp.callback_query(F.data == "use_cases")
async def use_cases_handler(callback: CallbackQuery):
    await callback.message.answer("📍 Где применяется:\n— Продажи\n— Консультации\n— Запись на услуги\n— Презентация бизнеса\n— Автоматизация заявок")

@dp.callback_query(F.data == "form")
async def form_start(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "name"}
    save_memory(memory)
    await callback.message.answer("Как мне к вам обращаться, сэр? 😊", reply_markup=cancel_keyboard)

@dp.callback_query(F.data == "chat")
async def chat_mode(callback: CallbackQuery):
    memory = load_memory()
    user_id = str(callback.from_user.id)
    memory[user_id] = {"stage": "chat"}
    save_memory(memory)
    await callback.message.answer("Я рядом, можем просто пообщаться. Спросите что угодно 🌸")

@dp.message()
async def ai_handler(message: Message):
    user_id = str(message.from_user.id)
    memory = load_memory()
    session = memory.get(user_id, {})
    text = message.text.strip().lower()
    name = session.get("name")

    if any(p in text for p in request_phrases):
        memory[user_id] = {"stage": "name"}
        save_memory(memory)
        await message.answer("Давайте оформим заявку. Как мне к вам обращаться? 😊", reply_markup=cancel_keyboard)
        return

    if session.get("stage") == "name":
        session["name"] = message.text.strip()
        session["stage"] = "goal"
        await message.answer("Что вы хотите создать, сэр? Например: Telegram-бот для записи в салон ✨", reply_markup=cancel_keyboard)
    elif session.get("stage") == "goal":
        session["goal"] = message.text.strip()
        session["stage"] = "price"
        await message.answer("Есть ли у вас ориентир по бюджету? Например: до 30 000 ₽ 💸", reply_markup=cancel_keyboard)
    elif session.get("stage") == "price":
        session["price"] = message.text.strip()
        session["stage"] = "media"
        await message.answer("Есть фото, видео или ссылка на ваш проект? Можно просто описание ✍️", reply_markup=cancel_keyboard)
    elif session.get("stage") == "media":
        session["media"] = message.text.strip()
        session["stage"] = "done"
        memory[user_id] = session
        save_memory(memory)
        text = (
            f"<b>Новая заявка от {session.get('name')}</b>\n\n"
            f"<b>Цель:</b> {session.get('goal')}\n"
            f"<b>Бюджет:</b> {session.get('price')}\n"
            f"<b>Материалы:</b> {session.get('media')}\n"
            f"<b>Telegram:</b> @{message.from_user.username or '—'}"
        )
        await bot.send_message(chat_id=OWNER_ID, text=text)
        await message.answer("Спасибо большое, ваша заявка отправлена 🌹 Я скоро передам всё моему создателю!")
    else:
        for key, q in faq_data.items():
            if text == key or q.lower() in text:
                response = await openai_client.chat.completions.create(
                    model="gpt-4",
                    messages=[
                        {"role": "system", "content": "Ты Telegram-ассистентка по имени Элиан. Отвечай на FAQ кратко, тепло, с предложением перейти к заявке."},
                        {"role": "user", "content": q}
                    ],
                    temperature=0.6
                )
                await message.answer(response.choices[0].message.content)
                return

        prompt = (
            f"Ты умная и обаятельная Telegram-ассистентка по имени Элиан. Говори с теплом и пользой. "
            f"Если пользователь интересуется, предлагай помощь и мягко подталкивай к оформлению заявки."
        )
        content = f"{name + ', ' if name else ''}{message.text.strip()}"
        response = await openai_client.chat.completions.create(
            model="gpt-4",
            messages=[{"role": "system", "content": prompt}, {"role": "user", "content": content}],
            temperature=0.75
        )
        await message.answer(response.choices[0].message.content)
    memory[user_id] = session
    save_memory(memory)


async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
