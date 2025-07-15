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
                "🤖 <b>Я — Элиан</b>, твой Telegram-ассистент и продающий бот 💫\n\n"
                "Я умею:\n"
                "• 💬 Общаться с клиентами 24/7\n"
                "• 🔥 Продавать за тебя\n"
                "• ✉️ Принимать заявки, делать презентации\n"
                "• 📣 Делать рассылки и вовлекать\n\n"
                "Ты можешь расслабиться — я всё объясню клиенту вместо тебя 🧠\n"
                "👇 Нажми кнопку, чтобы посмотреть, как я работаю:"
            ),
            reply_markup=keyboard
        )
    else:
        await message.answer("📸 Стартовое фото не найдено. Пожалуйста, добавь файл в images/photo1.jpg")

@router.callback_query(F.data == "features")
async def features(callback: CallbackQuery):
    await callback.message.answer(
        "⚙️ <b>Что умеет такой бот:</b>\n"
        "• 💬 Автоответы на вопросы\n"
        "• 🧠 ИИ-ассистент 24/7 (Элиан)\n"
        "• 🔥 Продаёт без продавца\n"
        "• 📸 Показывает фото/товар\n"
        "• ✉️ Принимает заявки\n"
        "• 📣 Делает рассылки\n"
        "• 🎯 Всё настраивается под бизнес"
    )

@router.callback_query(F.data == "services")
async def services(callback: CallbackQuery):
    await callback.message.answer(
        "💼 <b>Услуги:</b>\n\n"
        "🔹 Бот-презентация — от 5 000 ₽\n"
        "🔹 Бот-ассистент с ИИ — от 10 000 ₽\n"
        "🔹 Бот-продажник / автоворонка — от 15 000 ₽\n"
        "🔹 Бот-рассылка с анкетой — от 20 000 ₽\n\n"
        "✨ Всё под ключ, просто и без лишних слов"
    )

@router.callback_query(F.data == "trust")
async def trust(callback: CallbackQuery):
    await callback.message.answer(
        "🙌 <b>Почему мне доверяют:</b>\n\n"
        "✅ Говорю по-человечески, не как бот\n"
        "✅ Работаю стабильно 24/7\n"
        "✅ Помогаю тебе экономить время\n"
        "✅ Упакована красиво, как сайт — только проще\n"
        "📌 Готова стать частью твоей команды"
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
        await callback.message.answer("❌ Фото не найдены. Добавь их в папку images")

@router.callback_query(F.data == "ask")
async def ask_ai(callback: CallbackQuery):
    await callback.message.answer("🧠 Задай вопрос — Элиан ответит просто, по делу и с заботой.")

@router.message()
async def gpt_answer(message: Message):
    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[
                {"role": "system", "content": (
                    "Ты — ИИ-девушка по имени Элиан. Ты работаешь как Telegram-бот-презентация, "
                    "объясняешь услуги, подсказываешь клиенту, чем бот может быть полезен. "
                    "Отвечай тепло, без 'здравствуйте', без воды, с заботой и уважением. "
                    "Пиши уверенно, кратко, по делу, как ассистент-помощник бизнесмена."
                )},
                {"role": "user", "content": message.text}
            ],
            temperature=0.7,
            max_tokens=500
        )
        await message.answer(response.choices[0].message.content.strip())
    except Exception:
        await message.answer("⚠️ Сейчас не могу ответить. Попробуй позже.")

# FSM-заявка

class Form(StatesGroup):
    name = State()
    goal = State()
    business = State()
    deadline = State()
    media = State()
    link = State()
    contact = State()
    comment = State()

@router.callback_query(F.data == "request")
async def handle_request(call: CallbackQuery, state: FSMContext):
    await call.message.answer("👋 Давай подберем тебе бота!\n\nКак тебя зовут?")
    await state.set_state(Form.name)

@router.message(Form.name)
async def form_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("🎯 Какую задачу должен решать бот?\n\n💡 Например: продавать, консультировать, собирать заявки...")
    await state.set_state(Form.goal)

@router.message(Form.goal)
async def form_goal(message: Message, state: FSMContext):
    await state.update_data(goal=message.text)
    await message.answer("🏢 Под какой бизнес бот нужен?\n\n💡 Например: детский сад, франшиза, авто, маркетинг...")
    await state.set_state(Form.business)

@router.message(Form.business)
async def form_business(message: Message, state: FSMContext):
    await state.update_data(business=message.text)
    await message.answer("🕒 Когда нужен бот?\n\n💡 Например: срочно, в течение недели, не горит")
    await state.set_state(Form.deadline)

@router.message(Form.deadline)
async def form_deadline(message: Message, state: FSMContext):
    await state.update_data(deadline=message.text)
    await message.answer("📎 Хочешь прикрепить фото, видео или логотип? (необязательно)")
    await state.set_state(Form.media)

@router.message(Form.media, F.photo | F.video | F.document)
async def form_media_upload(message: Message, state: FSMContext):
    await state.update_data(media="📎 Файл(ы) получены")
    await message.answer("🌐 Есть сайт, соцсети или канал? Укажи ссылку или напиши 'нет'")
    await state.set_state(Form.link)

@router.message(Form.media)
async def form_media_skip(message: Message, state: FSMContext):
    await state.update_data(media="⛔ Без вложений")
    await message.answer("🌐 Есть сайт, соцсети или канал? Укажи ссылку или напиши 'нет'")
    await state.set_state(Form.link)

@router.message(Form.link)
async def form_link(message: Message, state: FSMContext):
    await state.update_data(link=message.text)
    await message.answer("📞 Как с тобой связаться? (ник в телеге, номер, WhatsApp)")
    await state.set_state(Form.contact)

@router.message(Form.contact)
async def form_contact(message: Message, state: FSMContext):
    await state.update_data(contact=message.text)
    await message.answer("✍️ Хочешь что-то добавить? Или напиши 'нет'")
    await state.set_state(Form.comment)

@router.message(Form.comment)
async def form_comment(message: Message, state: FSMContext):
    data = await state.get_data()
    full = (
        f"✅ <b>Новая заявка</b>\n\n"
        f"👤 Имя: {data['name']}\n"
        f"🎯 Цель: {data['goal']}\n"
        f"🏢 Бизнес: {data['business']}\n"
        f"🕒 Срок: {data['deadline']}\n"
        f"{data['media']}\n"
        f"🌐 Ссылки: {data['link']}\n"
        f"📞 Контакт: {data['contact']}\n"
        f"📝 Комментарий: {message.text}"
    )
    await message.answer(full)
    await state.clear()

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
