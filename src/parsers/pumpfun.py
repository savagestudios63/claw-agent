import aiohttp
import logging
import hashlib

logger = logging.getLogger("claw.parser.pumpfun")

API_URL = "https://frontend-api.pump.fun/coins"


class PumpFunParser:
    def __init__(self, session: aiohttp.ClientSession):
        self.session = session
        self.name = "PumpFun"

    async def fetch(self) -> list[dict]:
        try:
            params = {"limit": 20, "offset": 0, "sort": "created_timestamp", "order": "DESC", "includeNsfw": "false"}
            async with self.session.get(API_URL, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
        except Exception as e:
            logger.warning(f"PumpFun fetch error: {e}")
            return []

        drops = []
        for coin in data:
            mint = coin.get("mint", "")
            if not mint:
                continue

            has_twitter = bool(coin.get("twitter"))
            has_website = bool(coin.get("website"))
            market_cap = coin.get("usd_market_cap", 0)

            if not (has_twitter or has_website) or market_cap > 50000:
                continue

            drops.append({
                "id": hashlib.md5(f"pumpfun:{mint}".encode()).hexdigest(),
                "name": coin.get("name", "Unknown"),
                "protocol": "PumpFun",
                "url": f"https://pump.fun/{mint}",
                "farm_url": None,
                "farm_type": "wallet",
                "contract": mint,
                "description": coin.get("description", "")[:200],
                "deadline": None,
                "reward": f"${round(market_cap):,} mcap",
            })

        return drops
