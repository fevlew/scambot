import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# ── Конфиг ──────────────────────────────────────────────
BOT_TOKEN = "8285989829:AAEYFcFWlRVGDyyMNUtDdJgxeMcwVRbyJ6c"
ADMIN_ID = 8024094923

GIRLS = {
    "nika": {
        "name": "Ника",
        "name_acc": "Нику",
        "emoji": "👱‍♀️",
        "photo": "nika.jpg",
        "desc": "нежная блондинка с голубыми глазами",
    },
    "vika": {
        "name": "Вика",
        "name_acc": "Вику",
        "emoji": "🦊",
        "photo": "vika.jpg",
        "desc": "сексуальные каштановые волосы с большими...",
    },
    "sveta": {
        "name": "Света",
        "name_acc": "Свету",
        "emoji": "👩",
        "photo": "sveta.jpg",
        "desc": "страстная брюнетка с идеальной фигурой",
    },
}

PACKS = {
    "150": {"name": "Базовый", "emoji": "💎", "price": 150, "desc": "10 фото и 2 видео"},
    "300": {"name": "Стандарт", "emoji": "👑", "price": 300, "desc": "25 фото и 8 видео"},
    "750": {"name": "VIP", "emoji": "💥", "price": 750, "desc": "50 фото и 20 видео"},
}

PAYMENT_DETAILS = (
    "💳 Номер карты: 1234 5678 9012 3456\n"
    "👤 Получатель: Иван Иванов\n"
    "💰 Банк: Тинькофф"
)

# ── Логирование ─────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

# ── Инициализация ───────────────────────────────────────
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)


# ── Стейты ──────────────────────────────────────────────
class OrderState(StatesGroup):
    choosing_girl = State()
    choosing_pack = State()


# ── Клавиатуры ──────────────────────────────────────────
def start_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔥 Да, хочу посмотреть! 🔥", callback_data="want_girls")]
        ]
    )


def girls_kb() -> InlineKeyboardMarkup:
    buttons = []
    for code, girl in GIRLS.items():
        buttons.append([InlineKeyboardButton(text=f"{girl['emoji']} {girl['name']}", callback_data=f"girl_{code}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def packs_kb() -> InlineKeyboardMarkup:
    buttons = []
    for code, pack in PACKS.items():
        buttons.append([InlineKeyboardButton(text=f"{pack['emoji']} {pack['name']} — {pack['price']} руб.", callback_data=f"pack_{code}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def payment_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Я оплатил", callback_data="i_paid")],
            [InlineKeyboardButton(text="🔙 Назад к пакетам", callback_data="back_to_packs")],
        ]
    )


# ── Хендлеры ────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    logger.info("Пользователь %s нажал /start", message.from_user.id)
    await state.clear()
    await message.answer(
        "👋 Привет, любитель прекрасного!\n\n"
        "Не хочешь немного развлечься? У нас есть кое-что особенное...\n"
        "🔥 Эксклюзивные фото и видео самых горячих девушек.\n"
        "💰 Всего за небольшую сумму ты получишь доступ к закрытому контенту 18+.",
        reply_markup=start_kb(),
    )


@router.callback_query(F.data == "want_girls")
async def show_girls(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    logger.info("Пользователь %s смотрит девушек", callback.from_user.id)

    for code, girl in GIRLS.items():
        caption = f"{girl['emoji']} {girl['name']} — {girl['desc']}."
        photo_path = girl["photo"]

        if os.path.isfile(photo_path):
            try:
                await callback.message.answer_photo(
                    photo=FSInputFile(photo_path),
                    caption=caption,
                )
            except Exception as e:
                logger.warning("Ошибка отправки фото %s: %s", photo_path, e)
                await callback.message.answer(f"[фото недоступно]\n{caption}")
        else:
            logger.warning("Файл не найден: %s", photo_path)
            await callback.message.answer(f"[фото не найдено]\n{caption}")

    await callback.message.answer(
        "👇 Выбери ту, которая тебя заинтересовала:",
        reply_markup=girls_kb(),
    )
    await state.set_state(OrderState.choosing_girl)


@router.callback_query(OrderState.choosing_girl, F.data.startswith("girl_"))
async def choose_girl(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    girl_code = callback.data.replace("girl_", "")
    girl = GIRLS.get(girl_code)

    if girl is None:
        await callback.message.answer("❌ Неизвестная модель.", reply_markup=girls_kb())
        return

    await state.update_data(girl_code=girl_code, girl_name_acc=girl["name_acc"])
    logger.info("Пользователь %s выбрал %s", callback.from_user.id, girl["name"])

    await callback.message.answer(
        f"Отличный выбор! Ты выбрал {girl['name_acc']}.\n\nТеперь выбери пакет с контентом:",
        reply_markup=packs_kb(),
    )
    await state.set_state(OrderState.choosing_pack)


@router.callback_query(OrderState.choosing_pack, F.data.startswith("pack_"))
async def choose_pack(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    pack_code = callback.data.replace("pack_", "")
    pack = PACKS.get(pack_code)

    if pack is None:
        await callback.message.answer("❌ Неизвестный пакет.", reply_markup=packs_kb())
        return

    user_data = await state.get_data()
    girl_name = user_data.get("girl_name_acc", "—")

    await state.update_data(pack_name=pack["name"], pack_price=pack["price"])

    await callback.message.answer(
        f"🛒 Твой заказ:\n"
        f"👤 Модель: {girl_name}\n"
        f"📦 Пакет: {pack['name']} ({pack['desc']})\n"
        f"💰 Сумма: {pack['price']} руб.\n\n"
        f"💳 Реквизиты для оплаты:\n{PAYMENT_DETAILS}\n\n"
        f"⏳ После оплаты нажми «Я оплатил».\n"
        f"Проверка может занять до 15 минут.",
        reply_markup=payment_kb(),
    )


@router.callback_query(F.data == "back_to_packs")
async def back_to_packs(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer("🔄 Выбери пакет заново:", reply_markup=packs_kb())
    await state.set_state(OrderState.choosing_pack)


@router.callback_query(F.data == "i_paid")
async def process_paid(callback: CallbackQuery, state: FSMContext):
    await callback.answer()

    user_data = await state.get_data()
    girl_name = user_data.get("girl_name_acc", "—")
    pack_name = user_data.get("pack_name", "—")
    pack_price = user_data.get("pack_price", 0)

    user = callback.from_user
    username = f"@{user.username}" if user.username else f"id:{user.id}"

    await callback.message.answer(
        "✅ Спасибо! Твоя заявка принята.\n"
        "Администратор проверит оплату в ближайшее время.\n"
        "Контент придёт в личные сообщения.\n\n"
        "⏱ Ожидайте до 15 минут."
    )

    try:
        await bot.send_message(
            ADMIN_ID,
            f"🔔 Новая заявка!\n\n"
            f"👤 {username} (id: {user.id})\n"
            f"👸 Модель: {girl_name}\n"
            f"📦 {pack_name} — {pack_price} руб.\n\n"
            f"Проверь оплату и отправь контент.",
        )
    except Exception as e:
        logger.error("Ошибка отправки админу: %s", e)

    await state.clear()


# ── Запуск ──────────────────────────────────────────────
async def main():
    logger.info("Удаляю вебхук...")
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Бот запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())