import os
from datetime import time
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TIMEZONE = ZoneInfo("Asia/Singapore")

HABITS = [
    "typing speed practice (5mins) ",
    "airplane mode while travelling",
    "pomodoro study sessions",
    "skip coolspot coffee",
    "10k steps",
]


def habit_keyboard(completed=None):
    completed = completed or set()
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(
            f'{"⬤" if i in completed else "⠀⃝"} {habit}',
            callback_data=f"habit:{i}",
        )]
        for i, habit in enumerate(HABITS)
    ])


async def send_daily_checkin(context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(
        chat_id=context.job.chat_id,
        text="Daily habit check-in — tap each habit you completed:",
        reply_markup=habit_keyboard(),
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    for job in context.job_queue.get_jobs_by_name(f"daily:{chat_id}"):
        job.schedule_removal()

    context.job_queue.run_daily(
        send_daily_checkin,
        time=time(hour=21, minute=0, tzinfo=TIMEZONE),
        chat_id=chat_id,
        name=f"daily:{chat_id}",
    )

    await update.message.reply_text(
        "You’re all set! I’ll send this checklist every day at 9:00 PM Singapore time."
    )
    await update.message.reply_text(
        "Daily habit check-in — tap each habit you completed:",
        reply_markup=habit_keyboard(),
    )


async def checkin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Daily habit check-in — tap each habit you completed:",
        reply_markup=habit_keyboard(),
    )


async def habit_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    index = int(query.data.split(":")[1])
    completed = context.user_data.setdefault("completed_today", set())

    if index in completed:
        completed.remove(index)
    else:
        completed.add(index)

    await query.edit_message_reply_markup(reply_markup=habit_keyboard(completed))


def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is missing from your .env file")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("checkin", checkin))
    app.add_handler(CallbackQueryHandler(habit_button, pattern=r"^habit:"))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
