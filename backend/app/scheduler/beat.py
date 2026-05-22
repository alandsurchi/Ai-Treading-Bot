from app.core.celery_app import celery_app

celery_app.conf.beat_schedule = {
    "sync-eurusd-h1": {
        "task": "market_data.sync_historical",
        "schedule": 60 * 30,
        "args": ("EURUSD", "H1", 7),
    },
    "strategy-evaluate-universe": {
        "task": "strategy.evaluate_universe",
        "schedule": 60 * 5,
    },
    "research-seed-repos": {
        "task": "research.ingest_allowlisted_repos",
        "schedule": 60 * 60 * 24,
    },
    "research-seed-web": {
        "task": "research.ingest_allowlisted_web",
        "schedule": 60 * 60 * 24,
    },
    "learning-scan-and-learn": {
        "task": "learning.scan_and_learn",
        "schedule": 60 * 30,
    },
    "learning-process-closed-trades": {
        "task": "learning.process_closed_trades",
        "schedule": 60,
    },
    "learning-generate-daily-summary": {
        "task": "learning.generate_daily_summary",
        "schedule": 60 * 60 * 24,
    },
}
