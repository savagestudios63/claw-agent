import aiohttp
import logging
import hashlib
from datetime import datetime

logger = logging.getLogger("claw.parser.monkeydao")

AIRDROPS_URL = "https://airdrop.monkedao.io/api/drops"


class MonkeyDaoParser:
    def __init__(self, session: aiohttp.ClientSession):
        self.session = session
        self._seen: set[str] = set()

    async def fetch(self) -> list[dict]:
        try:
            async with self.session.get(AIRDROPS_URL, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
        except Exception as e:
            logger.warning(f"MonkeyDAO fetch error: {e}")
            return []

        drops = []
        items = data if isinstance(data, list) else data.get("drops", [])
        for item in items:
            drop_id = str(item.get("id") or item.get("slug") or "")
            if not drop_id or drop_id in self._seen:
                continue

            end_date = item.get("endDate") or item.get("end_date")
            now = datetime.utcnow().isoformat()
            if end_date and end_date < now:
                continue

            self._seen.add(drop_id)
            drops.append({
                "id": hashlib.md5(f"monkeydao:{drop_id}".encode()).hexdigest(),
                "name": item.get("name") or item.get("title", "Airdrop"),
                "protocol": "MonkeyDAO",
                "url": item.get("url") or f"https://airdrop.monkedao.io",
                "farm_url": item.get("farm_url"),
                "farm_type": "http",
                "contract": item.get("contract"),
                "description": item.get("description", "")[:200],
                "deadline": end_date,
                "reward": item.get("reward") or item.get("amount"),
            })

        return drops
