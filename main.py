import os
import logging
import asyncio
import openai
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.types import Message, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())
openai.api_key = OPENAI_API_KEY

class Form(StatesGroup):
    name = State()
    business = State()
    goal = State()
    functions = State()
    contacts = State()
    media = State()

def start_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📥 Оставить заявку", callback_data="start_form")],
        [InlineKeyboardButton(text="💡 Посмотреть функции", callback_data="features")],
        [InlineKeyboardButton(text="📊 Почему это работает?", callback_data="why")],
        [InlineKeyboardButton(text="🏆 Истории успеха", callback_data="success")],
        [InlineKeyboardButton(text="💼 Услуги", callback_data="services")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts"),
         InlineKeyboardButton(text="❤️ Отзывы", callback_data="feedback")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
    ])

@dp.message(F.text.lower() == "/start")
async def cmd_start(message: Message):
    name = message.from_user.first_name
    photo = FSInputFile("images/photo2.jpg")
    text = (
        f"{name}, привет! Я — <b>Элиан</b>, Telegram‑ассистентка 🤖💖\n\n"
        "Я здесь, чтобы быть рядом. Помогать, подсказывать и вдохновлять."
        " Не просто бот, а часть вашей команды.\n\n"
        "Могу принимать заявки, вовлекать клиентов, давать идеи."
        " А ещё — просто слушать и отвечать по‑человечески 🌷\n\n"
        "Готова начать, когда будешь готов(а)."
    )
    await bot.send_photo(message.chat.id, photo=photo, caption=text, reply_markup=start_keyboard())

@dp.callback_query(F.data == "start_form")
async def start_form(call, state: FSMContext):
    await state.set_state(Form.name)
    await call.message.answer("❤️ Как к вам обращаться?\n(Например: Анна, Илья, «Команда ABC»)")
    await call.answer()

@dp.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(Form.business)
    await message.answer("🧩 Что вы делаете?\n(Кратко: ниша, услуга, проект)")

@dp.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await state.set_state(Form.goal)
    await message.answer("🎯 Что ожидаете от бота?\n(Пример: заявки, консультации, аналитика)")

@dp.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await state.set_state(Form.functions)
    await message.answer("🔧 Какие функции важны?\n(Например: анкеты, кнопки, CRM-интеграция)")

@dp.message(Form.functions)
async def form_functions(message: Message, state: FSMContext):
    await state.update_data(functions=message.text)
    await state.set_state(Form.contacts)
    await message.answer("📞 Как с вами связаться?\n(Telegram, номер, сайт, почта)")

@dp.message(Form.contacts)
async def form_contacts(message: Message, state: FSMContext):
    await state.update_data(contacts=message.text)
    await state.set_state(Form.media)
    await message.answer("📎 Хотите добавить пример или подробнее описать? (Фото, видео, голос, текст)")

@dp.message(Form.media)
async def form_finish(message: Message, state: FSMContext):
    await state.update_data(media=message.text)
    data = await state.get_data()
    result = "\n".join(f"<b>{k.capitalize()}</b>: {v}" for k, v in data.items())
    await message.answer("✅ Спасибо! Всё передано. С вами свяжутся в ближайшее время 💖")
    await bot.send_message(OWNER_ID, f"<b>Новая заявка:</b>\n{result}")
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
    files = sorted([f for f in os.listdir("images/reviews") if f.endswith(".jpg")])
    media = [InputMediaPhoto(media=FSInputFile(f"images/reviews/{file}")) for file in files]
    if media:
        await bot.send_media_group(call.message.chat.id, media)
    else:
        await call.message.answer("Пока отзывов нет, но скоро появятся 💫")
    await call.answer()

@dp.callback_query(F.data == "help")
async def help(call):
    await call.message.answer("💬 Если что-то неясно — я помогу! Просто напишите.")
    await call.answer()

@dp.callback_query(F.data == "success")
async def success(call):
    await call.message.answer(
        "🏆 Истории успеха:\n\n"
        "• Клиент из автониши получил заявки за 1 день после запуска\n"
        "• У школы выросли заявки на 40% после добавления квизов\n"
        "• Малый бизнес стал отвечать быстрее и сократил время общения вдвое\n\n"
        "Бот — это не магия. Это инструмент, который работает, если его включить ✨"
    )
    await call.answer()

async def gpt_answer(user: Message):
    name = user.from_user.first_name
    sys = (
        "Ты — Элиан, дружелюбная Telegram‑ассистентка. Отвечай тепло, красиво, по‑человечески.\n"
        "Будь живой, избегай повторов. Не используй шаблоны.\n"
        "Пиши от женского лица, но не переигрывай. Можно немного характера — лёгкого, доброго.\n"
        "Не отвечай длинно: до 3 абзацев или 300 слов.\n"
        f"Обращайся по имени: {name}.\n"
        "Если это уместно — можешь использовать лёгкие эмоции или эмодзи, но не злоупотребляй.\n"
        "Они должны быть естественной частью фразы. Не пиши шаблонные действия вроде ‘улыбнулась’.\n"
    )
    resp = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": sys},
            {"role": "user", "content": user.text}
        ],
        max_tokens=300,
        temperature=0.85,
        n=1
    )
    return resp.choices[0].message.content.strip()

@dp.message()
async def handle_all(message: Message, state: FSMContext):
    if await state.get_state():
        return
    text = message.text.lower()
    skip = any(k in text for k in ["я хочу", "начать", "заявка", "кнопки", "продолжить"])
    if skip:
        return
    try:
        answer = await gpt_answer(message)
        await message.answer(answer)
    except Exception:
        await message.answer("Прости, возникла ошибка в моём сердце 😔 Попробуй ещё раз.")

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
