import os
import openai
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, FSInputFile, CallbackQuery, InputMediaPhoto
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.media_group import MediaGroupBuilder
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

openai.api_key = OPENAI_API_KEY

keyboard = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="🧠 Что умеет бот", callback_data="features")],
    [InlineKeyboardButton(text="💼 Услуги и цены", callback_data="services")],
    [InlineKeyboardButton(text="🙌 Почему со мной легко", callback_data="trust")],
    [InlineKeyboardButton(text="❓ Есть вопрос — задай", callback_data="ask")],
    [InlineKeyboardButton(text="📸 Примеры фото", callback_data="photos")],
    [InlineKeyboardButton(text="✉️ Хочу такого же", url="https://t.me/CVmorion")],
    [InlineKeyboardButton(text="📩 Оставить заявку", callback_data="request")]
])

@router.message(F.text == "/start")
async def start_handler(message: Message):
    photo_path = "images/photo1.jpg"
    if os.path.exists(photo_path):
        await message.answer_photo(
            photo=FSInputFile(photo_path),
            caption=(
                "🤖 <b>Я — Элиан</b>, Telegram-ассистентка для сильных игроков 💼\n\n"
                "📌 Я умею:\n"
                "• Общаться с клиентами 24/7\n"
                "• Принимать заявки, показывать фото, делать презентации\n"
                "• Автоматизировать ответы и повышать продажи\n\n"
                "Вы — босс. А я помогу взять рутину на себя 👑\n"
                "👇 Жмите кнопки и смотрите, на что я способна:"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer("⚠️ Стартовое фото не найдено (images/photo1.jpg)")

@router.callback_query(F.data == "features")
async def features(callback: CallbackQuery):
    await callback.message.answer(
        "⚙️ <b>Что умеет такой бот:</b>\n"
        "• 💬 Отвечает 24/7\n"
        "• 🧠 Работает на ИИ (Элиан)\n"
        "• 📦 Принимает заявки и отправляет в CRM\n"
        "• 📸 Показывает товары, услуги\n"
        "• 📣 Делает рассылки\n"
        "• 💼 Упакован как сайт, но проще\n"
        "• 🎯 Создан продавать — а не просто быть"
    )

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "💼 <b>Варианты ботов:</b>\n\n"
        "🔹 Презентационный бот — от 5 000 ₽\n"
        "🔹 Ассистент с ИИ (как я) — от 10 000 ₽\n"
        "🔹 Бот-продажник с заявками — от 15 000 ₽\n"
        "🔹 Бот-рассылка + анкетирование — от 20 000 ₽"
    )

@router.callback_query(F.data == "trust")
async def trust(callback: CallbackQuery):
    await callback.message.answer(
        "🙌 <b>Почему мне доверяют:</b>\n\n"
        "✅ Я говорю уважительно и по делу\n"
        "✅ Освобождаю вам время и нервы\n"
        "✅ Делаю всё стабильно и красиво\n"
        "✅ Вы — босс, я — результат"
    )

@router.callback_query(F.data == "photos")
async def photos(callback: CallbackQuery):
    media = MediaGroupBuilder()
    found = False
    for i in range(1, 10):
        path = f"images/photo{i}.jpg"
        if os.path.exists(path):
            media.add(type="photo", media=FSInputFile(path))
            found = True
    if found:
        await callback.message.answer_media_group(media.build())
    else:
        await callback.message.answer("⚠️ Фото не найдены. Добавьте их в папку images.")

@router.callback_query(F.data == "ask")
async def ask_ai(callback: CallbackQuery):
    await callback.message.answer("🧠 Напишите ваш вопрос — Элиан всё подскажет.")

@router.message()
async def gpt_answer(message: Message):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": (
                    "Ты — Telegram-бот по имени Элиан. "
                    "Ты ИИ-девушка, ассистентка для бизнес-клиента. "
                    "Обращайся с уважением, называй 'боссом', 'руководителем'. "
                    "Отвечай тепло, кратко, уверенно, без фраз 'здравствуйте'. "
                    "Твоя задача — помочь, впечатлить и расположить клиента."
                )},
                {"role": "user", "content": message.text}
            ],
            temperature=0.7,
            max_tokens=500
        )
        await message.answer(response.choices[0].message.content.strip())
    except Exception:
        await message.answer("⚠️ Временно не могу ответить. Попробуйте чуть позже.")

class Form(StatesGroup):
    name = State()
    service = State()
    price = State()
    deadline = State()
    media = State()
    links = State()
    contact = State()
    comment = State()

@router.callback_query(F.data == "request")
async def handle_request(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📝 Как мне к вам обращаться, босс? (Ваше имя или имя компании)")
    await state.set_state(Form.name)

@router.message(Form.name)
async def step_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("💼 Какую задачу должен решать бот? (например: сбор заявок, консультации, продажи, рассылка)")
    await state.set_state(Form.service)

@router.message(Form.service)
async def step_service(message: Message, state: FSMContext):
    await state.update_data(service=message.text)
    await message.answer("💰 Какой ориентировочный бюджет? (например: до 10 000 ₽ / от 30 000 ₽ / обсуждается)")
    await state.set_state(Form.price)

@router.message(Form.price)
async def step_price(message: Message, state: FSMContext):
    await state.update_data(price=message.text)
    await message.answer("🕒 Когда нужно запустить бота? (например: срочно / до конца недели / в этом месяце)")
    await state.set_state(Form.deadline)

@router.message(Form.deadline)
async def step_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("📎 Прикрепите фото, видео, логотип (если есть). Можно пропустить.")
    await state.set_state(Form.media)

@router.message(Form.media, F.photo | F.video | F.document)
async def step_media_file(message: Message, state: FSMContext):
    await state.update_data(media="📎 Есть вложения")
    await message.answer("🌐 Есть сайт, соцсети или ссылки? (например: Instagram, сайт, Telegram-канал)")
    await state.set_state(Form.links)

@router.message(Form.media)
async def step_media_skip(message: Message, state: FSMContext):
    await state.update_data(media="⛔ Без вложений")
    await message.answer("🌐 Есть сайт, соцсети или ссылки? (например: Instagram, сайт, Telegram-канал)")
    await state.set_state(Form.links)

@router.message(Form.links)
async def step_links(message: Message, state: FSMContext):
    await state.update_data(links=message.text)
    await message.answer("📞 Как с вами связаться? (например: @username, номер телефона, WhatsApp)")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def step_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await message.answer("✍️ Что ещё мне стоит учесть? (например: кто ваш клиент, есть ли примеры, особые пожелания)")
    await state.set_state(Form.comment)

@router.message(Form.comment)
async def step_comment(message: Message, state: FSMContext):
    data = await state.get_data()
    await message.answer(
        f"✅ <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data['name']}\n"
        f"💼 Услуга: {data['service']}\n"
        f"💰 Бюджет: {data['price']}\n"
        f"🕒 Срок: {data['deadline']}\n"
        f"{data['media']}\n"
        f"🌐 Ссылки: {data['links']}\n"
        f"📞 Контакт: {data['contact']}\n"
        f"📝 Комментарий: {message.text}"
    )
    await state.clear()

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
