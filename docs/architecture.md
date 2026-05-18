# Architecture

## Overview
The system is split into a FastAPI backend, a Next.js web dashboard, and shared infrastructure services.

## Core Components
- Web dashboard: Next.js with TypeScript, Tailwind CSS, and shadcn/ui
- API services: FastAPI for orchestration and module services
- Data layer: PostgreSQL for trading and analytics data
- Queue/cache: Redis with Celery for background jobs

## Module Map
- market_data
- technical_analysis
- strategies
- ai_models
- risk_management
- execution
- backtesting
- learning
- knowledge_base
- notifications
- scheduler

## Data Flow
Web dashboard -> REST/WebSocket -> FastAPI -> Engines -> Broker and data providers
