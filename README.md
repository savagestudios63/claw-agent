# Claw Agent
**Solana drop monitor with auto-farming and instant alerts**

Claw Agent is a real-time monitoring and execution system for Solana airdrops and token events. It continuously scans multiple protocols, detects new opportunities the moment they appear, and instantly notifies subscribers — with optional automated claiming and on-chain interaction.

---

## Architecture
```
┌───────────────────────────────┐
│     Solana Protocols          │   ← PumpFun, Jupiter, MonkeyDAO
└──────────────┬────────────────┘
               │
┌──────────────▼────────────────┐
│        Parser Layer           │   ← protocol-specific data extraction
└──────────────┬────────────────┘
               │
┌──────────────▼────────────────┐
│        Monitor Engine         │   ← deduplication + detection
└──────────────┬────────────────┘
               │
┌──────────────▼────────────────┐
│        Queue System           │   ← async processing of drops
└──────────────┬────────────────┘
               │
┌──────────────▼────────────────┐
│        Auto-Farmer            │   ← HTTP + on-chain execution
└──────────────┬────────────────┘
               │
┌──────────────▼────────────────┐
│        Telegram Bot           │   ← alerts + user commands
└──────────────┬────────────────┘
               │
┌──────────────▼────────────────┐
│        SQLite Database        │   ← drops, users, farm state
└───────────────────────────────┘
```

---

## Core Logic
- Scans multiple Solana sources at fixed intervals  
- Normalizes and deduplicates detected drops  
- Pushes new events into processing queue  
- Sends instant alerts to subscribers  
- Optionally executes farming logic (HTTP or on-chain)  

---

## Detection Model
```
Drop = New(ID) AND NotSeen(ID)
```
If new drop detected → notify + enqueue for farming

---

## Data Model
- **Drop** — id, protocol, metadata, reward, deadline  
- **Subscriber** — Telegram user ID  
- **Farm Task** — status, retries, execution result  
- **Config** — environment-based settings  

---

## Runtime Behavior
- Fully async system (aiohttp + task queue)  
- Modular parser architecture (plug new protocols easily)  
- Retry-based farming with failure handling  
- Local-first storage (SQLite, no external infra)  
- Optional wallet-based execution via Solana RPC  

---

## Repository Layout
```
claw-agent/
├── main.py
├── src/
│   ├── bot.py
│   ├── monitor.py
│   ├── farmer.py
│   ├── db.py
│   └── parsers/
│       ├── pumpfun.py
│       ├── jupiter.py
│       └── monkeydao.py
├── config/
│   └── settings.py
├── .env.example
└── requirements.txt
```