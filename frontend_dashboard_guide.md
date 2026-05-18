# Apex AI Automated Forex Trading Platform
## Complete Frontend Web Dashboard - Features & Component Blueprint

> [!NOTE]
> This guide provides a full, exhaustive technical specification of every view, component, WebSocket integration, and feature available in your Next.js 14 frontend dashboard (`frontend_web`).

---

## 1. Overview Dashboard (`/overview`)
The central command center of the entire application. It integrates live WebSocket data streams and REST APIs to provide a comprehensive look at the bot's live operations.

```mermaid
graph TD
    A[Overview Page] --> B[Bot Command Center Control Panel]
    A --> C[Metric Tiles Grid]
    A --> D[Live Market Pulse & Signals List]
    A --> E[Interactive Candle Chart]
    A --> F[Manual Trade Ticket]
    A --> G[Live Journal Snapshot]
```

### Key Components

#### A. Bot Command Center Control Panel (Premium Top Section)
* **Status Badge:** A breathing status pill representing the bot's exact active mode (`Idle` in gray, `Demo Trading` in emerald with ping animation, `Studying` in amber, `Live Trading` in bold orange).
* **Control Actions:**
  * **Start Demo Trading:** Places the bot in `demo_trading` mode, prompting background workers to evaluate the market every 5 minutes.
  * **Start Study:** Instructs the AI brain to evaluate structure and compile market logs.
  * **Run Now:** Bypasses scheduling to run an instant full scanning cycle across all selected pairs.
  * **Stop All:** Forces the bot to immediately abort active loops and return to `Idle`.
* **Quick Stats:** Integrates live metrics directly from the backend command center:
  * *Signals Generated:* Total alerts created by technical criteria.
  * *Trades Executed:* Total trades executed in the current session.
  * *Win Rate:* Active percentage of profitable closed trades.
  * *Kill Switch:* Red-alert status showing if the global system safety shutoff is engaged.

#### B. Metric Tiles Grid (4-Tile System)
* **Total P&L:** Accumulated financial returns across all demo/live closed positions.
* **Daily P&L:** Running P&L calculation specifically for closed trades today.
* **Live Balance:** Programmatically read from your MT5 account (`balance` and `equity`) or estimated fallback based on database state.
* **Open Positions:** Instant visual count of active positions in MetaTrader 5.

#### C. Market Pulse & Live Signals List
* **Live Signals:** Displays a list of real-time trading signals (e.g. `XAUUSD`, `EURUSD`, `GBPUSD`) parsed directly from the strategy database. Shows:
  * Symbol names.
  * Signal Bias (`BUY` in green, `SELL` in red, `NO_TRADE` in gray).
  * Strategy Confidence level (0 to 100%).
* **Stream Status Panel:** Monitors the live WebSocket connection status (`open`, `connecting`, `closed`) and prints the timestamp of the last heartbeat ping.

#### D. Technical Candle Chart (`MarketChart` component)
* Renders historical candlestick data from PostgreSQL (`MarketCandle` table) using custom chart rendering libraries, mapping open, high, low, close, and volume structures on `H1` or `M30` timeframes.

#### E. Manual Trade Ticket (`TradeTicket` component)
* Allows you to queue trades manually into the database pipeline:
  * Inputs for *Symbol*, *Side* (Buy/Sell), *Quantity*, *Entry Price*, *Slippage*, *Spread*, *Stop Loss*, and *Take Profit*.
  * **Safety Pop-up confirmation:** Displays a breakdown of transaction parameters and checks if the trade respects maximum risk thresholds (notional limits, max slippage, spread) before allowing submission.

#### F. Journal Snapshot (`JournalRow` component)
* Shows a clean summary of the latest 4 trades including opened timestamps, sizes, directions, and net realized P&L.

---

## 2. Settings Configuration Screen (`/settings`)
Exposes all system settings, enabling immediate runtime parameter changes without requiring service restarts.

### Configuration Fields

| Setting Group | Parameters | Details |
| :--- | :--- | :--- |
| **MetaTrader 5 Integration** | Login, Password, Server name, Terminal Executable Path | Allows direct configuration of your MT5 terminal connection. Includes a **"Test MT5 Connection"** button to confirm authorization instantly. |
| **Technical Strategy Limits** | Min Trade Confidence (0-100), Default Lot Size (Lot Quantity), Active Symbols, Active Timeframes |
| *Min Trade Confidence:* Limits executions to higher-probability setups (e.g. 50-65).<br>*Default Lot Size:* Auto-lot quantity for bot trades (e.g., 0.1).<br>*Active Symbols:* e.g. `XAUUSD,EURUSD`. |
| **Pre-Trade Risk Gates** | Max Notional Size, Max Spread allowed, Max Slippage allowed, Daily Loss Limit, Max Drawdown | Enforces pre-trade sanity checks: rejects execution if spreads are too wide or daily drawdowns exceed boundaries. |
| **Automation Schedules** | Auto-Learning Toggle, Study Schedule Cron | Configures periodic training runs and automated study schedules (e.g. hourly cron triggers). |

---

## 3. Risk & Drawdown Monitor (`/risk`)
A specialized control panel to monitor portfolio risk and manage the platform's global safety gates.

### Features
* **Global Kill Switch:** A prominent toggle button to instantly cease all trading operations and close active positions if needed.
* **Risk Gates Monitor:** Real-time visual status cards confirming that spreads, slippages, and notional sizes are within limits.
* **Drawdown Progress Gauges:** Circular progress rings showing daily losses and overall peak-to-trough drawdowns against limits.

---

## 4. RAG Knowledge Bank (`/knowledge`)
Integrates directly with the **Qdrant Vector Database** to let you view, search, and ingest semantic resources for Retrieval-Augmented Generation.

### Features
* **Semantic Search Input:** Enter technical keywords (e.g. "Liquidity Sweep" or "RSI divergence") to run vector similarity searches against all indexed PDFs, manuals, and trading notes, returning snippet text and relevance scores.
* **Document Ingestor Portal:** Drag-and-drop or select PDF and text files. The backend automatically splits, chunks, embeds, and indexes them into the Qdrant database.
* **Indexed Library:** A list of all documents currently residing in the vector search index with checksums and page dimensions.

---

## 5. Backtest Studio (`/backtests`)
Enables historical testing of the technical strategy over selected date ranges before deployment.

### Features
* **Backtest Request Form:** Configure a test run by choosing a symbol, timeframe, start/end dates, and technical inputs.
* **Completed Runs Logs:** View past results with key metric printouts (Total trades, win rate, profit factor, drawdown peak, and average R-multiple).

---

## 6. Command Center & Audit Logger (`/command-center`)
A developers' window into live server operations.

### Features
* System Mode Controller allows manual override of core service modes.
* System Log feeds events from FastAPI, Celery, and MT5 integrations in real-time, allowing you to catch errors or track trade execution steps live.
