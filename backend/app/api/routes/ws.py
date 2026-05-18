from datetime import datetime, timezone
import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(prefix="/ws")


class ConnectionManager:
    def __init__(self) -> None:
        self.active_connections: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)

    async def broadcast(self, message: dict) -> None:
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except RuntimeError:
                self.disconnect(connection)


manager = ConnectionManager()
status_manager = ConnectionManager()


@router.websocket("/market")
async def market_stream(websocket: WebSocket) -> None:
    await manager.connect(websocket)
    from app.market_data.mt5_client import MT5Client
    from app.core.config import settings
    
    client = MT5Client(settings)
    try:
        client.connect()
        while True:
            symbols = [s.strip() for s in settings.strategy_symbols.split(",")]
            quotes = {}
            for sym in symbols:
                try:
                    tick = client.get_tick(sym)
                    quotes[sym] = {"bid": tick["bid"], "ask": tick["ask"]}
                except Exception:
                    pass
                    
            account = {}
            try:
                if client._mt5 is not None:
                    info = client._mt5.account_info()
                    if info:
                        account = {
                            "balance": info.balance,
                            "equity": info.equity,
                            "margin": info.margin,
                            "margin_free": info.margin_free
                        }
            except Exception:
                pass
                
            positions = []
            try:
                positions = client.get_positions()
            except Exception:
                pass

            payload = {
                "type": "market_data",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "quotes": quotes,
                "account": account,
                "positions": positions
            }
            await websocket.send_json(payload)
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        manager.disconnect(websocket)
    finally:
        client.shutdown()


@router.websocket("/status")
async def command_status_stream(websocket: WebSocket) -> None:
    await status_manager.connect(websocket)
    try:
        while True:
            from app.core.database import SessionLocal
            from app.services.command_center import build_status_payload

            async with SessionLocal() as db:
                snap = await build_status_payload(db)
            await websocket.send_json(
                {"type": "command_status", "data": snap.model_dump()}
            )
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        status_manager.disconnect(websocket)
