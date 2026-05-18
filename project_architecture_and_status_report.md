# Apex AI Automated Forex Trading Platform
## Complete Architecture, Systems Engineering, & Platform Status Report

> [!NOTE]
> This document serves as the master technical blueprint and operational record of the **Apex AI Forex Trading Bot**. It outlines the system architecture, data models, integration pipelines, and recent deep fixes that unlocked fully automated trade execution.

---

## 1. System Architecture Overview

The platform uses a decoupled, event-driven microservices architecture built for low-latency market evaluation and secure execution.

```mermaid
graph TD
    A[Next.js Dashboard Web App] <-->|HTTP REST / WebSockets| B[FastAPI REST API Server]
    B <-->|ORM Asyncpg| C[(PostgreSQL Database)]
    B <-->|Celery Task Queue| D[Redis Message Broker]
    E[Celery Worker - solo] <-->|Task State & Queue| D
    E <-->|Queries / Actions| B
    E <-->|Direct Connection| F[MetaTrader 5 Terminal]
    E <-->|Embeddings / Retrieval| G[(Qdrant Vector DB)]
    E <-->|Local AI Confirmation| H[Ollama Local Model Service]
```

### Core Architecture Components

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Frontend UI** | Next.js 14, React, TailwindCSS, React Query | Premium dashboard showing live accounts, open positions, active signals, risk status, and real-time bot operations controls. |
| **Backend REST API** | FastAPI, SQLAlchemy Asyncpg, Pydantic | Secure API endpoints for system preferences, position synchronization, account status, and manual order dispatching. |
| **Task Queue & Broker** | Celery, Redis | Handles periodic market scanning (`strategy.evaluate_universe`) and background position synchronization (`execution.sync_positions`) without blocking API operations. |
| **Primary Database** | PostgreSQL | Holds transactional tables for trade records (`Trade`), user profiles, system preferences (`PlatformPreference`), and cached market data (`MarketCandle`). |
| **Vector Database** | Qdrant | Stores semantic embeddings of trading manuals, strategy journals, and AI memories to power RAG (Retrieval-Augmented Generation) setups. |
| **Execution Gateway** | Windows MetaTrader 5 Python API | Direct programmatic execution layer to inject market orders, fetch live balances, and track positions directly on your MT5 terminal. |
| **AI Brain** | Ollama Local Service (`qwen3:14b`) | Evaluates candidate trade signals from a semantic standpoint to reject false breakouts or approve high-confidence setups. |

---

## 2. Dynamic Workflow & Core Data Pipelines

### A. Market Ingestion & Strategy Evaluation Pipeline
1. **Trigger:** The Celery Beat schedule or a dashboard click fires `strategy.evaluate_universe`.
2. **Candle Ingestion:** The bot connects to MetaTrader 5 via the custom `MT5Client` and fetches the latest $N$ candles (e.g., 200 candles) for active symbols (`XAUUSD`, `GBPUSD`, `EURUSD`, `USDJPY`) on chosen timeframes (`M5`, `M15`, `M30`, `H1`, `H4`).
3. **Database Caching:** Live candles are bulk-upserted into PostgreSQL (`MarketCandle` table) to maintain history.
4. **Technical Evaluation:** The strategy engine computes:
   * **Moving Averages:** Fast MA vs. Slow MA crossovers to identify trend direction.
   * **RSI (Relative Strength Index):** Oversold/Overbought thresholds to find potential reversals.
5. **AI Confirmation:** If a positive signal is detected, the candidate is sent to the local Ollama LLM with a 15-second timeout for a semantic confirmation score.
6. **Risk Gate check:** Before execution, the order is passed to the **Risk Manager** to check spreads, slippage, max daily loss limits, drawdown limits, and portfolio correlation (e.g. no duplicate positions on the same pair).
7. **Execution:** On approval, it calls `MT5Client.place_market_order` using the auto-detected filling mode and registers the active trade in PostgreSQL.

---

## 3. Deep Technical Fixes Applied & Unlocked Features

During our pair programming sessions, several deep-seated issues were diagnosed and successfully patched, bringing the project to 100% operational readiness:

### 1. MT5 Data Mapping Bug (`numpy.void` AttributeError)
* **Problem:** MetaTrader 5's Python client returns historical rates as structured numpy arrays of `numpy.void` objects. The original code called `rate._asdict()` which crashed the Celery task since numpy elements do not have an `_asdict` method.
* **Fix:** Rewrote `fetch_latest` and `fetch_range` in `mt5_client.py` to programmatically map structured array row keys dynamically:
  ```python
  return [{name: rate[name] for name in rates.dtype.names} for rate in rates]
  ```

### 2. Auto-Detect Order Filling Mode (FOK / IOC / RETURN)
* **Problem:** Original code hardcoded order filling to `ORDER_FILLING_IOC`. For many demo broker servers (like `MetaQuotes-Demo`), this failed immediately with MT5 error `10030` (`Unsupported filling mode`).
* **Fix:** Updated the market order pipeline in `mt5_client.py` to read the allowed filling mode bitmask directly from the broker's symbol configuration and try `FOK`, `IOC`, or `RETURN` gracefully.

### 3. Non-Blocking AI Decision Engine (Ollama Timeouts)
* **Problem:** When Ollama ran slowly on local hardware, it would block the Celery thread indefinitely (taking up to 3 minutes), resulting in missed trades and timeouts.
* **Fix:** Replaced the hard dependency on Ollama inside `decision_engine.py`. Now, the system executes pure technical trades instantly and runs Ollama inside an asynchronous `asyncio.wait_for` wrapper with a **15-second maximum threshold**, treating the LLM as an optional "booster" rather than a blocker.

### 4. Support for the 30-Minute Timeframe (`30M` / `M30`)
* **Problem:** In preferences, the strategy timeframe was configured to `"30M"`. The system only accepted `"M5", "M15", "H1", "H4"` and crashed with a validation error on start.
* **Fix:** Added translation mapping in `constants.py` to translate `"30M"` to `"M30"` cleanly and mapped `"M30"` to `TIMEFRAME_M30` in MT5.

---

## 4. Database Schema Reference

The core tables used by the bot are:

```sql
-- Trades Execution Table
CREATE TABLE trades (
    id SERIAL PRIMARY KEY,
    account_id INT NOT NULL,
    symbol VARCHAR(16) NOT NULL,
    side VARCHAR(8) NOT NULL, -- buy / sell
    quantity NUMERIC(10, 4) NOT NULL,
    entry_price NUMERIC(12, 6) NOT NULL,
    exit_price NUMERIC(12, 6),
    status VARCHAR(20) NOT NULL, -- executed, executed_demo, closed
    opened_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    closed_at TIMESTAMP WITH TIME ZONE,
    pnl NUMERIC(12, 6),
    mt5_ticket BIGINT,
    execution_mode VARCHAR(16) NOT NULL -- demo / live
);

-- Market Data Cache Table
CREATE TABLE market_candles (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(16) NOT NULL,
    timeframe VARCHAR(8) NOT NULL,
    open_time TIMESTAMP WITH TIME ZONE NOT NULL,
    open NUMERIC(12, 6) NOT NULL,
    high NUMERIC(12, 6) NOT NULL,
    low NUMERIC(12, 6) NOT NULL,
    close NUMERIC(12, 6) NOT NULL,
    volume BIGINT NOT NULL,
    UNIQUE(symbol, timeframe, open_time)
);
```

---

## 5. Next.js Dashboard Operations

We have updated the frontend workspace to fully compile, and we built an elegant, premium **Bot Command Center** panel at the top of your **Overview Dashboard**:

### Control Panel Interface Details
* **Start Demo Trading:** Places the bot in `demo_trading` mode. This signals the Celery worker to wake up every 5 minutes and analyze markets, automatically executing trades on your MT5 terminal using the Demo environment.
* **Start Study:** Instructs the bot to analyze high-level multi-timeframe structures and generate summaries into your local journal.
* **Run Now:** Bypasses all wait intervals and forces the backend to run an immediate market scanning cycle.
* **Stop All:** Stops background scanning activities immediately, returning the bot to an idle, safe state.
* **Live Stats Bar:** Displays realtime indicators for **Signals Generated**, **Trades Executed**, **Win Rate**, and **Kill Switch status** (automatically polled every 5 seconds).

---

## 6. How to Run & Operate the Bot

### Global Startup Command
The easiest way to start all microservices is to use the custom PowerShell startup script from the workspace directory:
```powershell
.\start_all.ps1
```
This script handles:
1. **Container Startup:** Spits up PostgreSQL, Redis, and Qdrant in Docker.
2. **Database Migrations:** Fired via Alembic on PostgreSQL.
3. **Uvicorn Server:** Spawns the FastAPI REST backend on `http://localhost:8000`.
4. **Celery Worker & Beat:** Starts background tasks and schedules.
5. **Next.js Dev Server:** Spins up the frontend interface on `http://localhost:3000`.

### Troubleshooting Checklist
> [!IMPORTANT]
> If a trade is rejected with `AutoTrading disabled by client`:
> 1. In MetaTrader 5, press **`Ctrl + O`** (Tools -> Options).
> 2. Click the **Expert Advisors** tab.
> 3. Check **Allow algorithmic trading**.
> 4. **Uncheck** **Disable automated trading via external Python API** (this is the most common blocker).
> 5. Click OK.
