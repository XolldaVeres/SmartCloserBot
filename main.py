import os
import logging
import asyncio
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from openai import AsyncOpenAI

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
openai_client = AsyncOpenAI(api_key=OPENAI_API_KEY)

class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()

questions = {
    Form.name: "❤️ Как к вам обращаться?\n(Например: Анна, Илья, «Команда ABC»)",
    Form.business: "🧩 Что вы делаете?\n(Кратко: ниша, услуга, проект)",
    Form.goal: "🎯 Что ожидаете от бота?\n(Пример: заявки, консультации, аналитика)",
    Form.functions: "🔧 Какие функции важны?\n(Например: анкеты, кнопки, CRM-интеграция)",
    Form.contacts: "📞 Как с вами связаться?\n(Telegram, номер, сайт, почта)",
    Form.media: "📎 Хотите добавить пример или подробнее описать? (Фото, видео, голос, текст)"
}

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message):
    name = message.from_user.first_name
    photo = FSInputFile("images/photo2.jpg")
    await message.answer_photo(
        photo,
        caption=(
            f"✨ Привет, {name}! Я — Элиан, Telegram‑ассистент 💌\n\n"
            "Собираю заявки, отвечаю на вопросы, помогаю клиентам.\n"
            "Напишите мне — отвечу с теплом 😊"
        ),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
            [InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="features")],
            [InlineKeyboardButton(text="📊 Почему это работает?", callback_data="why")],
            [InlineKeyboardButton(text="💼 Услуги", callback_data="services")],
            [
                InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
                InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")
            ],
            [InlineKeyboardButton(text="❓ Помощь", callback_data="help")]
        ])
    )

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer(questions[Form.name])
    await call.answer()

@dp.message(Form.name, Form.business, Form.goal, Form.functions, Form.contacts, Form.media)
async def handle_form(message: Message, state: FSMContext):
    await state.update_data({(await state.get_state()).split(":")[-1]: message.text})
    current = await state.get_state()
    next_state = {
        Form.name: Form.business,
        Form.business: Form.goal,
        Form.goal: Form.functions,
        Form.functions: Form.contacts,
        Form.contacts: Form.media,
        Form.media: None
    }[eval(current.split(":")[-1])]

    if next_state:
        await state.set_state(next_state)
        await message.answer(questions[next_state])
    else:
        data = await state.get_data()
        summary = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
        await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
        await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{summary}")
        await state.clear()

@dp.callback_query(F.data == "features")
async def features(call):
    await call.message.answer(
        "✨ Я могу:\n"
        "• Принимать заявки\n"
        "• Вести диалог\n"
        "• Интегрировать CRM и рассылки\n"
        "• Давать отчёты и вовлекать через квизы\n\n"
        "Напишите, если хотите обсудить конкретно 📩"
    )
    await call.answer()

@dp.callback_query(F.data == "why")
async def why(call):
    await call.message.answer(
        "📊 Почему Telegram‑бот — это выгодно?\n\n"
        "• Автоматизирует 80% общения\n"
        "• Обрабатывает заявки 24/7\n"
        "• Выглядит живым, вызывает доверие\n"
        "• Продаёт без давления\n"
        "• Вовлекает вместо «холодных» рассылок\n\n"
        "Бот — это часть бренда. Он говорит с тоном вашей команды, помогает, запоминается."
    )
    await call.answer()

@dp.callback_query(F.data == "services")
async def services(call):
    await call.message.answer(
        "💼 Услуги и цены:\n\n"
        "• Простой бот с заявкой: 5 000 – 10 000 ₽\n"
        "• Бот с рассылкой, квизами, CRM: 20 000 – 50 000 ₽\n"
        "• Полный под ключ: с дизайном, ИИ и сопровождением — обсуждается индивидуально 💎\n\n"
        "Напишите — подберём лучшее под ваш запрос!"
    )
    await call.answer()

@dp.callback_query(F.data == "contacts")
async def contacts(call):
    await call.message.answer("📱 Telegram: @your_manager\n🌐 Сайт: your-landing.site")
    await call.answer()

@dp.callback_query(F.data == "feedback")
async def feedback(call):
    await call.message.answer("❤️ Скоро добавим отзывы довольных клиентов!")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call):
    await call.message.answer("💬 Если что-то неясно — я помогу! Просто напишите.")
    await call.answer()

async def gpt_answer(message: Message):
    name = message.from_user.first_name
    user_input = message.text
    max_tokens = 300 if len(user_input) > 100 else 200

    try:
        completion = await openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": f"Ты — Элиан, Telegram‑ассистент. Пиши тепло, красиво, как человек. Не длинно. Обращайся по имени: {name}."},
                {"role": "user", "content": user_input}
            ],
            max_tokens=max_tokens,
            temperature=0.8,
        )
        return completion.choices[0].message.content.strip()
    except Exception:
        return "Прости, возникла ошибка в моём сердце 😔 Попробуй ещё раз."

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    skip = any(k in message.text.lower() for k in ["заявка", "начать", "кнопки", "продолжить"])
    if skip:
        return
    reply = await gpt_answer(message)
    await message.answer(reply)

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
