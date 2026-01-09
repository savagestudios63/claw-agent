import aiohttp
import logging
import hashlib

logger = logging.getLogger("claw.parser.jupiter")

API_URL = "https://token.jup.ag/strict"


class JupiterParser:
    def __init__(self, session: aiohttp.ClientSession):
        self.session = session
        self._known: set[str] = set()
        self._initialized = False

    async def fetch(self) -> list[dict]:
        try:
            async with self.session.get(API_URL, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status != 200:
                    return []
                data = await resp.json()
        except Exception as e:
            logger.warning(f"Jupiter fetch error: {e}")
            return []

        if not self._initialized:
            for token in data:
                self._known.add(token.get("address", ""))
            self._initialized = True
            return []

        new_tokens = []
        for token in data:
            addr = token.get("address", "")
            if addr and addr not in self._known:
                self._known.add(addr)
                new_tokens.append({
                    "id": hashlib.md5(f"jupiter:{addr}".encode()).hexdigest(),
                    "name": token.get("name", "Unknown"),
                    "protocol": "Jupiter",
                    "url": f"https://jup.ag/swap/SOL-{addr}",
                    "farm_url": None,
                    "farm_type": "wallet",
                    "contract": addr,
                    "description": f"New token listed on Jupiter strict list. Symbol: {token.get('symbol', '?')}",
                    "deadline": None,
                    "reward": "New listing",
                })

        return new_tokens
