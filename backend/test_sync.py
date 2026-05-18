import asyncio
from app.core.celery_app import celery_app
from app.scheduler.tasks import sync_historical

def test_sync():
    print("Sending sync_historical task for EURUSD...")
    try:
        res = sync_historical("EURUSD", "H1", 7)
        print("Result:", res)
    except Exception as e:
        print("ERROR:", e)

if __name__ == "__main__":
    test_sync()
