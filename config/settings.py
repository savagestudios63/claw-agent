import os
from dataclasses import dataclass


@dataclass
class Settings:
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    SOLANA_PRIVATE_KEY: str = os.getenv("SOLANA_PRIVATE_KEY", "")
    WALLET_ADDRESS: str = os.getenv("WALLET_ADDRESS", "")
    RPC_URL: str = os.getenv("RPC_URL", "https://api.mainnet-beta.solana.com")
    POLL_INTERVAL: int = int(os.getenv("POLL_INTERVAL", "30"))
    MAX_FARM_ATTEMPTS: int = int(os.getenv("MAX_FARM_ATTEMPTS", "3"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
