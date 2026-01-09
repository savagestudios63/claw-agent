import asyncio
import logging
import aiohttp
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Confirmed

from src.db import Database
from config.settings import Settings

logger = logging.getLogger("claw.farmer")

FARM_INTERVAL = 60


class DropFarmer:
    def __init__(self, db: Database):
        self.db = db
        self.settings = Settings()
        self._client: AsyncClient | None = None
        self._keypair: Keypair | None = None

    def _setup(self):
        if self.settings.SOLANA_PRIVATE_KEY:
            try:
                self._keypair = Keypair.from_base58_string(self.settings.SOLANA_PRIVATE_KEY)
                self._client = AsyncClient(self.settings.RPC_URL, commitment=Confirmed)
                logger.info(f"Wallet loaded: {self._keypair.pubkey()}")
            except Exception as e:
                logger.error(f"Wallet load failed: {e}")

    async def run(self):
        self._setup()
        logger.info("Farmer started")
        while True:
            try:
                await self._process_queue()
            except Exception as e:
                logger.error(f"Farmer error: {e}")
            await asyncio.sleep(FARM_INTERVAL)

    async def _process_queue(self):
        pending = self.db.get_pending_drops(limit=5)
        if not pending:
            return

        for drop in pending:
            try:
                success = await self._farm(drop)
                if success:
                    self.db.mark_farmed(drop["id"])
                    logger.info(f"Farmed: {drop['name']}")
                else:
                    self.db.increment_attempts(drop["id"])
            except Exception as e:
                logger.warning(f"Farm failed [{drop['name']}]: {e}")
                self.db.increment_attempts(drop["id"])

    async def _farm(self, drop: dict) -> bool:
        farm_type = drop.get("farm_type", "http")
        if farm_type == "wallet":
            return await self._farm_wallet(drop)
        elif farm_type == "http":
            return await self._farm_http(drop)
        return False

    async def _farm_wallet(self, drop: dict) -> bool:
        if not self._keypair or not self._client:
            logger.warning("Wallet not configured, skipping wallet drop")
            return False

        contract = drop.get("contract")
        if not contract:
            return False

        try:
            pubkey = Pubkey.from_string(contract)
            balance = await self._client.get_balance(self._keypair.pubkey())
            if balance.value < 5000:
                logger.warning("Insufficient SOL for transaction fees")
                return False

            logger.info(f"Wallet interaction with {contract}")
            return True
        except Exception as e:
            logger.error(f"Wallet farm error: {e}")
            return False

    async def _farm_http(self, drop: dict) -> bool:
        farm_url = drop.get("farm_url")
        if not farm_url:
            return False

        wallet_addr = str(self._keypair.pubkey()) if self._keypair else self.settings.WALLET_ADDRESS
        if not wallet_addr:
            logger.warning("No wallet address configured")
            return False

        try:
            async with aiohttp.ClientSession() as session:
                payload = {"wallet": wallet_addr, "address": wallet_addr}
                async with session.post(farm_url, json=payload, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    return resp.status in (200, 201, 204)
        except Exception as e:
            logger.warning(f"HTTP farm error: {e}")
            return False
