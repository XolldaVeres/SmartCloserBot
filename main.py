import logging
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import CommandStart
from aiogram import types
from dotenv import load_dotenv
import openai

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

openai.api_key = OPENAI_API_KEY

bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

user_data = {}

# КНОПКИ
keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🔍 Что умеет бот?", callback_data="about")],
    [InlineKeyboardButton(text="📝 Оставить заявку", callback_data="apply")],
    [InlineKeyboardButton(text="📷 Примеры и кейсы", callback_data="examples")],
    [InlineKeyboardButton(text="📞 Связаться с нами", url="https://t.me/CVmorion")]
])

@dp.message(CommandStart())
async def start(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        photo = FSInputFile(photo_path)
        await bot.send_photo(
            chat_id=message.chat.id,
            photo=photo,
            caption=(
                f"<b>Привет! Я твой ИИ-ассистент 🤖</b>\n\n"
                f"Я помогу тебе собрать заявку от клиента и красиво её оформить.\n"
                f"Просто отвечай по шагам — и всё сам сделаю.\n\n"
                f"Если не знаешь, что писать — я подскажу 🧠"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer(
            f"<b>Привет! Я твой ИИ-ассистент 🤖</b>\n\n"
            f"Я помогу тебе собрать заявку от клиента и красиво её оформить.\n"
            f"Просто отвечай по шагам — и всё сам сделаю.\n\n"
            f"Если не знаешь, что писать — я подскажу 🧠",
            reply_markup=keyboard
        )

@dp.callback_query(F.data == "about")
async def about(callback: CallbackQuery):
    await callback.message.answer(
        "📌 Этот бот собирает информацию от клиента:\n"
        "• Чем занимается\n"
        "• Что нужно от бота\n"
        "• Цель, стиль, бюджет\n"
        "• Есть ли материалы (фото, видео, текст)\n\n"
        "И передаёт тебе готовую анкету 💼"
    )

@dp.callback_query(F.data == "examples")
async def examples(callback: CallbackQuery):
    await callback.message.answer("📸 Примеры и кейсы можно посмотреть в нашем профиле или по запросу. Просто напиши 💬")

@dp.callback_query(F.data == "apply")
async def start_form(callback: CallbackQuery):
    user_data[callback.from_user.id] = {}
    await callback.message.answer("1️⃣ Чем вы занимаетесь? (Например: «Франшиза детского сада», «Приёмка квартир» и т.д.)")

@dp.message(F.text)
async def collect_info(message: Message):
    uid = message.from_user.id
    if uid not in user_data:
        return

    # ФИЛЬТР мусора через GPT
    response_check = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "Ты фильтр. Ответь только 'валидно' если сообщение — это адекватный ответ на деловой вопрос. Если это 'привет', 'ок', 'ясно', 'хз' и т.д. — ответь 'мусор'."},
            {"role": "user", "content": message.text}
        ]
    )
    if "мусор" in response_check.choices[0].message.content.lower():
        await message.answer("🧐 Попробуй чуть подробнее, чтобы я понял тебя и передал заявку правильно 🙏")
        return

    data = user_data[uid]

    steps = [
        "activity",
        "goal",
        "important",
        "materials",
        "ai_help",
        "budget"
    ]

    prompts = {
        "activity": "2️⃣ Что ты хочешь от бота? (Например: «Собирать заявки», «Продавать услуги», «Показывать примеры»)",
        "goal": "3️⃣ Что для тебя главное? (Доверие, простота, скорость и т.д.)",
        "important": "4️⃣ Есть ли у тебя фото, видео или текст? Напиши — «да» или «нет»",
        "materials": "5️⃣ Хочешь, чтобы бот с ИИ помогал отвечать? Напиши — «да» или «нет»",
        "ai_help": "6️⃣ Бюджет? Или сколько ты готов потратить?",
        "budget": None
    }

    for step in steps:
        if step not in data:
            data[step] = message.text
            next_step = prompts[step]
            if next_step:
                await message.answer(next_step)
            else:
                info = user_data.pop(uid)
                summary = (
                    f"📩 <b>Новая заявка от @{message.from_user.username}:</b>\n"
                    f"1. {info['activity']}\n"
                    f"2. {info['goal']}\n"
                    f"3. {info['important']}\n"
                    f"4. {info['materials']}\n"
                    f"5. {info['ai_help']}\n"
                    f"6. {info['budget']}"
                )
                await message.answer("🎉 Спасибо! Я передал твою заявку. Мы скоро с тобой свяжемся 🙌")
                await bot.send_message(chat_id=OWNER_ID, text=summary)
            break
    else:
        # Умный ответ от ИИ
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Ты ИИ-ассистент. Пиши тёпло, по делу, помогай, не флуди."},
                {"role": "user", "content": message.text}
            ]
        )
        reply = response.choices[0].message.content
        await message.answer(reply)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    dp.run_polling(bot)
