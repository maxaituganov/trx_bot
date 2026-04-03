# Telegram fitness group booking bot (manual week opening version)

import os
from datetime import datetime, timedelta
import pandas as pd

from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils import executor
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
TRAINER_ID = int(os.getenv("TRAINER_ID"))
GROUP_CHAT_ID = int(os.getenv("GROUP_CHAT_ID"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)

sessions = {}

TRAININGS = {
    "tuesday": {
        "name": "TRX круговая",
        "limit": 16,
        "weekday": 1
    },
    "thursday": {
        "name": "TRX Power Blocks",
        "limit": 15,
        "weekday": 3
    }
}


def create_keyboard():

    keyboard = InlineKeyboardMarkup()

    keyboard.add(
        InlineKeyboardButton("17:30", callback_data="slot_1730"),
        InlineKeyboardButton("18:30", callback_data="slot_1830")
    )

    keyboard.add(
        InlineKeyboardButton("Cancel booking", callback_data="cancel")
    )

    return keyboard


def get_next_weekday(target_weekday):

    today = datetime.now()

    days_ahead = target_weekday - today.weekday()

    if days_ahead <= 0:
        days_ahead += 7

    return today + timedelta(days=days_ahead)


async def create_training(date, training_name, limit):

    sessions[date] = {
        "name": training_name,
        "limit": limit,
        "17:30": [],
        "18:30": [],
        "cancelled": [],
        "waitlist": {
            "17:30": [],
            "18:30": []
        }
    }

    text = render_session_text(date)

    msg = await bot.send_message(
        GROUP_CHAT_ID,
        text,
        reply_markup=create_keyboard(),
        parse_mode="HTML"
    )

    sessions[date]["message_id"] = msg.message_id


async def create_week_schedule():

    for training in TRAININGS.values():

        next_date = get_next_weekday(training["weekday"])

        await create_training(
            next_date.strftime("%Y-%m-%d"),
            training["name"],
            training["limit"]
        )


@dp.message_handler(commands=["open_week"])
async def open_week_command(message: types.Message):

    if message.chat.id != GROUP_CHAT_ID:
        return

    await create_week_schedule()

    await message.reply("Запись на неделю открыта ✅")


@dp.callback_query_handler(lambda c: True)
async def handle_booking(callback: types.CallbackQuery):

    name = callback.from_user.full_name

    for date in sessions:

        if callback.message.message_id == sessions[date]["message_id"]:

            session = sessions[date]

            if callback.data == "cancel":

                removed = False

                for slot in ["17:30", "18:30"]:

                    if name in session[slot]:

                        session[slot].remove(name)
                        session["cancelled"].append(name)
                        removed = True

                if removed:

                    await update_message(date)

                await callback.answer("Booking cancelled")
                return

            slot = callback.data.replace("slot_", "")

            if name in session[slot]:

                await callback.answer("Already booked")
                return

            if len(session[slot]) >= session["limit"]:

                session["waitlist"][slot].append(name)
                await callback.answer("Added to waitlist")

            else:

                session[slot].append(name)
                await callback.answer("Booked successfully")

            await update_message(date)
            return


async def update_message(date):

    text = render_session_text(date)

    await bot.edit_message_text(
        text,
        GROUP_CHAT_ID,
        sessions[date]["message_id"],
        reply_markup=create_keyboard(),
        parse_mode="HTML"
    )


def render_session_text(date):

    session = sessions[date]

    text = f"<b>{date} | {session['name']} | limit: {session['limit']}</b>\n\n"

    for slot in ["17:30", "18:30"]:

        text += f"<b>{slot}</b>\n"

        for user in session[slot]:

            text += f"• {user}\n"

        if session["waitlist"][slot]:

            text += "\nReserve:\n"

            for user in session["waitlist"][slot]:

                text += f"• {user}\n"

        text += "\n"

    if session["cancelled"]:

        text += "Cancelled:\n"

        for user in session["cancelled"]:

            text += f"<s>{user}</s>\n"

    return text


async def on_startup(dp):

    print("Bot started successfully")


if __name__ == "__main__":

    executor.start_polling(dp, skip_updates=True, on_startup=on_startup)

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")

def run_web():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), Handler)
    server.serve_forever()

threading.Thread(target=run_web).start()

