import asyncio
import logging
import os
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram import Update
from dotenv import load_dotenv

from src.monitor import DropMonitor
from src.farmer import DropFarmer
from src.db import Database

load_dotenv()

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
    handlers=[
        logging.FileHandler("logs/bot.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("claw.bot")

db = Database()
monitor = DropMonitor(db)
farmer = DropFarmer(db)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    db.add_subscriber(chat_id)
    await update.message.reply_text(
        "🦅 *Claw Agent активирован*\n\n"
        "Мониторинг дропов запущен. Уведомления будут приходить автоматически.\n\n"
        "*/status* — статус мониторинга\n"
        "*/drops* — последние дропы\n"
        "*/stop* — остановить уведомления",
        parse_mode="Markdown"
    )


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    db.remove_subscriber(chat_id)
    await update.message.reply_text("🔕 Уведомления отключены.")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = db.get_stats()
    msg = (
        f"📊 *Claw Agent Stats*\n\n"
        f"🟢 Мониторинг: активен\n"
        f"💧 Найдено дропов: `{stats['total_drops']}`\n"
        f"✅ Сфармлено: `{stats['farmed']}`\n"
        f"⏳ В очереди: `{stats['pending']}`\n"
        f"👥 Подписчиков: `{stats['subscribers']}`"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")


async def drops(update: Update, context: ContextTypes.DEFAULT_TYPE):
    recent = db.get_recent_drops(limit=5)
    if not recent:
        await update.message.reply_text("📭 Пока дропов не найдено.")
        return

    lines = ["🗂 *Последние дропы:*\n"]
    for d in recent:
        status_icon = "✅" if d["farmed"] else "⏳"
        lines.append(
            f"{status_icon} [{d['name']}]({d['url']})\n"
            f"   └ `{d['protocol']}` • {d['found_at']}"
        )

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown", disable_web_page_preview=True)


async def run_background(app):
    asyncio.create_task(monitor.run(app))
    asyncio.create_task(farmer.run())


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN не задан в .env")

    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("drops", drops))

    app.post_init = run_background

    logger.info("Claw Agent запущен")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
