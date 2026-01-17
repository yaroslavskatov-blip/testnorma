import asyncio
import logging
import os
import sqlite3

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ================== CONFIG ==================
TOKEN = os.getenv("8456433046:AAF8Gu54rlrXE-Txuo4oSM_HyvEW_B14NJY")
if not TOKEN:
    raise RuntimeError("BOT_TOKEN not set in environment variables")

# ================== DATABASE ==================
conn = sqlite3.connect("admins.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS admins (
    user_id INTEGER PRIMARY KEY,
    nickname TEXT,
    rank TEXT,
    reports_answered INTEGER DEFAULT 0,
    norm_done INTEGER DEFAULT 0
)
""")
conn.commit()

def get_admin(user_id: int):
    cursor.execute("SELECT * FROM admins WHERE user_id=?", (user_id,))
    return cursor.fetchone()

def is_senior(rank: str) -> bool:
    return rank in ["ЗГА", "ГА", "СА", "Руководитель"]

# ================== BOT ==================
bot = Bot(TOKEN)
dp = Dispatcher()

@dp.message(Command("start"))
async def start(message: Message):
    if not get_admin(message.from_user.id):
        cursor.execute(
            "INSERT INTO admins VALUES (?, ?, ?, 0, 0)",
            (message.from_user.id, message.from_user.full_name, "Администратор")
        )
        conn.commit()

    kb = InlineKeyboardBuilder()
    kb.button(text="👤 Панель администратора", callback_data="admin_panel")
    kb.button(text="⭐ Панель старшего состава", callback_data="senior_panel")

    await message.answer(
        "CRMP Admin Bot",
        reply_markup=kb.as_markup()
    )

# ================== ADMIN PANEL ==================
@dp.callback_query(F.data == "admin_panel")
async def admin_panel(call: CallbackQuery):
    admin = get_admin(call.from_user.id)

    text = (
        "👤 Профиль администратора\n\n"
        f"Ник: {admin[1]}\n"
        f"Должность: {admin[2]}\n"
        f"Отвечено репортов: {admin[3]}\n"
        f"Норма: {'Сдана' if admin[4] else 'Не сдана'}"
    )

    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Сдать норму", callback_data="norm_done")

    await call.message.edit_text(text, reply_markup=kb.as_markup())

@dp.callback_query(F.data == "norm_done")
async def norm_done(call: CallbackQuery):
    cursor.execute(
        "UPDATE admins SET norm_done=1 WHERE user_id=?",
        (call.from_user.id,)
    )
    conn.commit()
    await call.answer("Норма успешно сдана")

# ================== SENIOR PANEL ==================
@dp.callback_query(F.data == "senior_panel")
async def senior_panel(call: CallbackQuery):
    admin = get_admin(call.from_user.id)
    if not is_senior(admin[2]):
        await call.answer("Нет доступа", show_alert=True)
        return

    cursor.execute(
        "SELECT nickname, rank, reports_answered FROM admins"
    )
    admins = cursor.fetchall()

    text = "⭐ Администрация сервера:\n\n"
    for a in admins:
        text += f"{a[0]} | {a[1]} | Репорты: {a[2]}\n"

    await call.message.edit_text(text)

# ================== RUN ==================
async def main():
    logging.basicConfig(level=logging.INFO)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
