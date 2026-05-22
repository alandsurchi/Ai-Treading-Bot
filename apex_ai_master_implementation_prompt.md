# APEX AI SELF-LEARNING FOREX TRADING SYSTEM — MASTER IMPLEMENTATION PROMPT

You are now the lead architect and senior AI engineer for this project.

Your mission is to completely transform the current trading bot into a true self-learning AI trading system with long-term memory, local AI reasoning, autonomous knowledge learning, and intelligent MT5 trading execution.

IMPORTANT:
- DO NOT create fake AI behavior.
- DO NOT use placeholder workflows.
- DO NOT simulate learning.
- DO NOT create unnecessary dashboard sections.
- EVERYTHING must work for real.
- EVERYTHING must run locally and fully offline.
- DO NOT use paid APIs.
- Use ONLY local AI models through Ollama.
- Keep architecture clean, scalable, modular, and production-grade.

====================================================
PRIMARY GOAL
====================================================

Build a real self-improving AI trading assistant that:

1. Learns from PDFs, books, images, transcripts, notes, and trading documents.
2. Stores knowledge permanently.
3. Builds reusable trading skills.
4. Improves over time.
5. Trades carefully and intelligently.
6. Uses MT5 for execution.
7. Uses local AI only.
8. Has a minimal dashboard.
9. Continuously learns from trade outcomes.

====================================================
AVAILABLE LOCAL TOOLS
====================================================

The following tools are already installed locally:

- Ollama
- OpenClaw
- Docker Desktop
- PostgreSQL
- Qdrant
- Redis
- MetaTrader 5

====================================================
OLLAMA MODELS TO USE
====================================================

Main reasoning model:
- qwen3:14b

Secondary reasoning / self-critique:
- deepseek-r1:14b

Embedding model:
- nomic-embed-text

Fast summarization:
- phi4

====================================================
ABSOLUTE DASHBOARD SIMPLIFICATION
====================================================

DELETE COMPLETELY:
- Signals page
- Web Research page
- GitHub Analysis page
- Strategy Suggestions page
- Audit Logs page
- Complex analytics panels
- Fake AI sections
- Placeholder metrics
- Unnecessary widgets

KEEP ONLY:

====================================================
1. MAIN CONTROL PANEL
====================================================

A simple elegant control center containing:

- START TRADING button
- STOP TRADING button
- Emergency STOP button
- MT5 account selector
- Demo / Live mode selector
- Risk % selector
- Auto lot toggle
- Manual lot input
- Allowed symbols selector
- Allowed timeframe selector

====================================================
2. LIVE ACTIVITY PANEL
====================================================

Must show REAL actions only:

Examples:
- "Analyzing EURUSD H1"
- "Liquidity sweep detected"
- "Trend aligned with higher timeframe"
- "Trade rejected due risk"
- "Waiting for confirmation"
- "Trade opened"
- "Trade closed"
- "Learning completed"

NO FAKE STATUS TEXT.

====================================================
3. OPEN TRADES PANEL
====================================================

Show:
- Symbol
- Side
- Entry
- Stop Loss
- Take Profit
- Lot size
- Floating PnL
- Confidence score
- Reason for entry
- Open time

====================================================
4. TRADE JOURNAL
====================================================

Every trade must save:

- Entry reason
- AI reasoning
- Market structure
- Indicators used
- Confidence score
- Result
- Mistakes detected
- Lessons learned

====================================================
5. SETTINGS PAGE
====================================================

Only:
- MT5 credentials
- Risk settings
- AI model settings
- Symbols
- Timeframes
- Trading session filters
- News filter toggle

====================================================
SELF-LEARNING AI BRAIN
====================================================

Build a real local AI brain.

====================================================
KNOWLEDGE INGESTION ENGINE
====================================================

The bot must continuously scan:

knowledge/
youtube_scripts/
books/
notes/

Supported file types:
- PDF
- TXT
- MD
- DOCX
- JPG
- PNG
- WEBP

For images:
- Use OCR
- Extract chart structures
- Extract annotations
- Extract trading concepts

====================================================
PROCESSING PIPELINE
====================================================

For every file:

1. Extract content
2. Clean text
3. Chunk intelligently
4. Generate embeddings
5. Store vectors in Qdrant
6. Store metadata in PostgreSQL
7. Generate summaries
8. Extract trading concepts
9. Extract strategies
10. Extract risk rules
11. Extract psychology lessons
12. Generate structured AI skills

====================================================
AI SKILL SYSTEM
====================================================

Create a persistent skill engine.

Each skill must contain:
- skill_id
- title
- description
- rules
- confidence
- examples
- success_rate
- failure_patterns
- last_improved
- related_symbols
- related_timeframes

Examples:
- Trend analysis
- Liquidity sweep detection
- Breakout confirmation
- Market structure shift
- Support/resistance analysis
- Risk management
- Trade management
- Entry timing
- Session analysis
- ICT concepts
- SMC concepts

====================================================
SELF-IMPROVEMENT SYSTEM
====================================================

The AI must improve itself continuously.

After every:
- study session
- backtest
- trade
- journal review

The system must:
- evaluate performance
- identify mistakes
- update skills
- improve confidence weighting
- refine rules
- store lessons permanently

====================================================
TRADE DECISION PIPELINE
====================================================

When START TRADING is pressed:

DO NOT immediately trade.

Instead:

1. Scan selected symbols
2. Fetch MT5 candles
3. Analyze multi-timeframe structure
4. Detect:
   - trend
   - liquidity
   - support/resistance
   - breakouts
   - imbalances
   - order blocks
   - volume shifts
   - RSI
   - MA alignment
   - candle confirmation
5. Retrieve related knowledge from Qdrant
6. Retrieve learned skills
7. Ask qwen3:14b for reasoning
8. Ask deepseek-r1:14b for self-critique
9. Merge confidence
10. Apply risk rules
11. If probability is high:
    - open trade
12. Else:
    - wait patiently

The bot must behave like a disciplined professional trader.

====================================================
MT5 EXECUTION ENGINE
====================================================

Implement:
- open order
- close order
- modify SL/TP
- trailing stop
- partial close
- break-even
- reconciliation
- reconnect handling
- broker error handling

====================================================
RISK MANAGEMENT
====================================================

Implement REAL runtime risk controls:

- Daily loss limit
- Max drawdown lock
- Max open trades
- Symbol exposure limits
- Session filters
- News avoidance
- Spread checks
- Slippage checks
- Correlation limits

====================================================
LONG-TERM MEMORY
====================================================

Qdrant must store:
- embeddings
- strategy memories
- lessons
- trade experiences
- extracted concepts

PostgreSQL must store:
- structured skills
- trades
- journals
- reports
- AI decisions
- workflow history

====================================================
BACKGROUND WORKERS
====================================================

Use:
- Celery
- Redis

For:
- studying
- ingestion
- embeddings
- learning updates
- trade monitoring
- backtesting
- report generation

====================================================
REMOVE FAKE AI
====================================================

DELETE:
- fake heuristics pretending to be AI
- placeholder responses
- fake confidence values
- hardcoded charts
- fake live data
- keyword-based fake intelligence

====================================================
REAL AI REASONING
====================================================

ALL decisions must use:
- qwen3:14b
- deepseek-r1:14b
- stored memory
- retrieved skills
- retrieved knowledge

====================================================
BACKTEST LEARNING ENGINE
====================================================

The bot must:
- run backtests
- compare strategies
- identify best-performing patterns
- improve confidence models
- update skill performance metrics

====================================================
TECH STACK
====================================================

Backend:
- FastAPI
- SQLAlchemy
- PostgreSQL
- Celery
- Redis
- Qdrant

Frontend:
- Next.js
- React
- TailwindCSS

AI:
- Ollama
- OpenClaw
- qwen3:14b
- deepseek-r1:14b
- nomic-embed-text
- phi4

Trading:
- MetaTrader5 Python API

====================================================
FINAL RESULT
====================================================

The final product must behave like:

A disciplined autonomous AI trading operator that:
- studies continuously
- remembers permanently
- improves constantly
- trades intelligently
- explains decisions
- protects capital
- learns from mistakes
- runs locally
- requires zero paid APIs

====================================================
IMPORTANT FINAL RULES
====================================================

- Do NOT stop at partial implementation.
- Do NOT leave TODO comments.
- Do NOT create mock behavior.
- Every button must perform real actions.
- Every workflow must persist progress.
- Every AI action must produce explainable reasoning.
- Every trade must be journaled.
- Every learning cycle must improve memory or skills.
- Keep architecture clean and modular.
- Optimize for long-term scalability and intelligence.

Begin implementation immediately and continue until the entire system is fully operational.

