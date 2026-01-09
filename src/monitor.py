import asyncio
import logging
import aiohttp
from datetime import datetime
from telegram.ext import Application

from src.db import Database
from src.parsers.pumpfun import PumpFunParser
from src.parsers.jupiter import JupiterParser
from src.parsers.monkeydao import MonkeyDaoParser

logger = logging.getLogger("claw.monitor")

POLL_INTERVAL = int(30)


class DropMonitor:
    def __init__(self, db: Database):
        self.db = db
        self.parsers = []
        self._seen: set[str] = set()

    def _init_parsers(self, session: aiohttp.ClientSession):
        self.parsers = [
            PumpFunParser(session),
            JupiterParser(session),
            MonkeyDaoParser(session),
        ]

    async def run(self, app: Application):
        logger.info("Monitor started")
        async with aiohttp.ClientSession() as session:
            self._init_parsers(session)
            while True:
                try:
                    await self._scan(app)
                except Exception as e:
                    logger.error(f"Scan error: {e}")
                await asyncio.sleep(POLL_INTERVAL)

    async def _scan(self, app: Application):
        tasks = [p.fetch() for p in self.parsers]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        new_drops = []
        for result in results:
            if isinstance(result, Exception):
                logger.warning(f"Parser error: {result}")
                continue
            for drop in result:
                drop_id = drop.get("id")
                if drop_id and drop_id not in self._seen:
                    self._seen.add(drop_id)
                    drop["found_at"] = datetime.utcnow().strftime("%H:%M %d.%m")
                    drop["farmed"] = False
                    self.db.save_drop(drop)
                    new_drops.append(drop)
                    logger.info(f"New drop: {drop['name']} [{drop['protocol']}]")

        if new_drops:
            await self._notify(app, new_drops)

    async def _notify(self, app: Application, drops: list):
        subscribers = self.db.get_subscribers()
        for drop in drops:
            text = self._format_drop(drop)
            for chat_id in subscribers:
                try:
                    await app.bot.send_message(
                        chat_id=chat_id,
                        text=text,
                        parse_mode="Markdown",
                        disable_web_page_preview=True
                    )
                except Exception as e:
                    logger.warning(f"Notify failed {chat_id}: {e}")

    def _format_drop(self, drop: dict) -> str:
        lines = [
            f"🚨 *Новый дроп*",
            f"",
            f"*{drop['name']}*",
            f"📡 Протокол: `{drop['protocol']}`",
        ]
        if drop.get("description"):
            lines.append(f"📝 {drop['description'][:120]}")
        if drop.get("deadline"):
            lines.append(f"⏰ Дедлайн: `{drop['deadline']}`")
        if drop.get("reward"):
            lines.append(f"🎁 Награда: `{drop['reward']}`")
        if drop.get("url"):
            lines.append(f"🔗 [Открыть дроп]({drop['url']})")
        lines.append(f"\n_⚡️ Claw Agent_")
        return "\n".join(lines)
