from datetime import datetime, timezone
from typing import Any
import time

from app.core.config import Settings, settings
from app.market_data.constants import normalize_timeframe


class MT5Client:
    def __init__(self, cfg: Settings | None = None) -> None:
        self._mt5 = None
        self.cfg = cfg or settings

    def connect(self) -> None:
        try:
            import MetaTrader5 as mt5  # type: ignore
        except ImportError as exc:
            raise RuntimeError("MetaTrader5 package is not installed.") from exc

        self._mt5 = mt5

        mt5_path = getattr(self.cfg, "mt5_path", None)
        if mt5_path:
            initialized = mt5.initialize(mt5_path)
        else:
            initialized = mt5.initialize()

        if not initialized:
            raise RuntimeError("MetaTrader 5 terminal initialization failed.")

        if self.cfg.mt5_login and self.cfg.mt5_password and self.cfg.mt5_server:
            authorized = mt5.login(
                self.cfg.mt5_login,
                password=self.cfg.mt5_password,
                server=self.cfg.mt5_server,
            )
            if not authorized:
                raise RuntimeError("MetaTrader 5 login failed.")

    def shutdown(self) -> None:
        if self._mt5 is not None:
            self._mt5.shutdown()

    def _timeframe(self, timeframe: str) -> int:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")
        normalized = normalize_timeframe(timeframe)
        mapping = {
            "M5": self._mt5.TIMEFRAME_M5,
            "M15": self._mt5.TIMEFRAME_M15,
            "M30": self._mt5.TIMEFRAME_M30,
            "H1": self._mt5.TIMEFRAME_H1,
            "H4": self._mt5.TIMEFRAME_H4,
        }
        return mapping[normalized]

    def fetch_range(
        self, symbol: str, timeframe: str, start_time: datetime, end_time: datetime
    ) -> list[dict[str, Any]]:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")

        rates = self._mt5.copy_rates_range(
            symbol,
            self._timeframe(timeframe),
            start_time,
            end_time,
        )
        if rates is None:
            raise RuntimeError("MetaTrader 5 returned no data.")
        return [{n: rate[n] for n in rates.dtype.names} for rate in rates]

    def fetch_latest(self, symbol: str, timeframe: str, limit: int) -> list[dict[str, Any]]:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")

        rates = self._mt5.copy_rates_from_pos(
            symbol,
            self._timeframe(timeframe),
            0,
            limit,
        )
        if rates is None:
            raise RuntimeError("MetaTrader 5 returned no data.")
        return [{n: rate[n] for n in rates.dtype.names} for rate in rates]

    def _ensure_symbol(self, symbol: str) -> None:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")

        info = self._mt5.symbol_info(symbol)
        if info is None:
            raise RuntimeError(f"Symbol not found: {symbol}")

        if not info.visible:
            if not self._mt5.symbol_select(symbol, True):
                raise RuntimeError(f"Failed to select symbol: {symbol}")

    def get_tick(self, symbol: str) -> dict[str, Any]:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")

        self._ensure_symbol(symbol)
        tick = self._mt5.symbol_info_tick(symbol)
        if tick is None:
            raise RuntimeError("MetaTrader 5 returned no tick data.")
        return tick._asdict()

    def get_spread(self, symbol: str) -> float:
        tick = self.get_tick(symbol)
        return float(tick["ask"] - tick["bid"])

    def place_market_order(
        self,
        symbol: str,
        side: str,
        volume: float,
        slippage: float | None = None,
        sl: float | None = None,
        tp: float | None = None,
    ) -> dict[str, Any]:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")

        self._ensure_symbol(symbol)
        tick = self.get_tick(symbol)
        side_lower = side.lower()
        if side_lower not in {"buy", "sell"}:
            raise ValueError("Side must be buy or sell.")

        order_type = (
            self._mt5.ORDER_TYPE_BUY if side_lower == "buy" else self._mt5.ORDER_TYPE_SELL
        )
        price = tick["ask"] if side_lower == "buy" else tick["bid"]
        deviation = int(slippage) if slippage is not None else 20

        # Determine supported filling mode from symbol info (bitmask: 1=FOK, 2=IOC, 4=RETURN)
        sym_info = self._mt5.symbol_info(symbol)
        filling_mode = self._mt5.ORDER_FILLING_FOK  # default: FOK works with most demo brokers
        if sym_info is not None:
            supported = int(sym_info.filling_mode)
            if supported & 2:
                filling_mode = self._mt5.ORDER_FILLING_IOC
            elif supported & 1:
                filling_mode = self._mt5.ORDER_FILLING_FOK
            elif supported & 4:
                filling_mode = self._mt5.ORDER_FILLING_RETURN

        request = {
            "action": self._mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(volume),
            "type": order_type,
            "price": float(price),
            "deviation": deviation,
            "magic": 20260512,
            "comment": "ApexAI",
            "type_time": self._mt5.ORDER_TIME_GTC,
            "type_filling": filling_mode,
        }

        if sl is not None:
            request["sl"] = float(sl)
        if tp is not None:
            request["tp"] = float(tp)

        # Try sending the order with retries and filling-mode fallbacks
        result = None
        for attempt in range(3):
            try:
                result = self._mt5.order_send(request)
            except Exception:
                result = None

            # If a transient failure (None), retry after backoff
            if result is None:
                time.sleep(0.4 * (attempt + 1))
                continue

            # If unsupported filling, attempt fallbacks
            retcode = getattr(result, "retcode", None)
            if retcode == 10030:
                for fallback in [
                    self._mt5.ORDER_FILLING_FOK,
                    self._mt5.ORDER_FILLING_IOC,
                    self._mt5.ORDER_FILLING_RETURN,
                ]:
                    if fallback == filling_mode:
                        continue
                    request["type_filling"] = fallback
                    try:
                        result = self._mt5.order_send(request)
                    except Exception:
                        result = None
                    if result is not None and getattr(result, "retcode", None) != 10030:
                        break

            # Non-transient or successful result — break loop
            if result is not None:
                break

            time.sleep(0.4 * (attempt + 1))

        if result is None:
            raise RuntimeError("MetaTrader 5 order_send failed after retries.")

        data = result._asdict()
        # Normalize ticket/order keys for callers
        if "order" not in data:
            for k in ("deal", "ticket"):
                if k in data:
                    data["order"] = data[k]
                    break

        return data

    def retcode_is_success(self, retcode: int) -> bool:
        if self._mt5 is None:
            return False
        return retcode in {
            self._mt5.TRADE_RETCODE_DONE,
            self._mt5.TRADE_RETCODE_PLACED,
            self._mt5.TRADE_RETCODE_DONE_PARTIAL,
        }

    def get_positions(self, symbol: str | None = None) -> list[dict[str, Any]]:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")
        if symbol:
            positions = self._mt5.positions_get(symbol=symbol)
        else:
            positions = self._mt5.positions_get()
        
        if positions is None:
            return []
        return [p._asdict() for p in positions]

    def close_position(self, ticket: int, deviation: int = 10) -> dict[str, Any]:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")
        
        position = self._mt5.positions_get(ticket=ticket)
        if not position:
            raise ValueError(f"Position {ticket} not found")
        position = position[0]
        
        tick = self._mt5.symbol_info_tick(position.symbol)
        if tick is None:
            raise RuntimeError("Tick data unavailable for closing")
            
        is_buy = position.type == self._mt5.POSITION_TYPE_BUY
        order_type = self._mt5.ORDER_TYPE_SELL if is_buy else self._mt5.ORDER_TYPE_BUY
        price = tick.bid if is_buy else tick.ask
        
        request = {
            "action": self._mt5.TRADE_ACTION_DEAL,
            "position": ticket,
            "symbol": position.symbol,
            "volume": position.volume,
            "type": order_type,
            "price": float(price),
            "deviation": deviation,
            "magic": 20260512,
            "comment": "ApexAI Close",
            "type_time": self._mt5.ORDER_TIME_GTC,
            "type_filling": self._mt5.ORDER_FILLING_IOC,
        }
        
        # retry pattern for closes
        result = None
        for attempt in range(3):
            try:
                result = self._mt5.order_send(request)
            except Exception:
                result = None
            if result is not None:
                break
            time.sleep(0.3 * (attempt + 1))

        if result is None:
            raise RuntimeError("MetaTrader 5 order_send failed for close position.")

        data = result._asdict()
        if "order" not in data:
            for k in ("deal", "ticket"):
                if k in data:
                    data["order"] = data[k]
                    break
        return data
        
    def modify_position(self, ticket: int, sl: float | None = None, tp: float | None = None) -> dict[str, Any]:
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")
            
        position = self._mt5.positions_get(ticket=ticket)
        if not position:
            raise ValueError(f"Position {ticket} not found")
        position = position[0]
        
        request = {
            "action": self._mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "symbol": position.symbol,
        }
        if sl is not None:
            request["sl"] = float(sl)
        if tp is not None:
            request["tp"] = float(tp)
            
        result = None
        for attempt in range(3):
            try:
                result = self._mt5.order_send(request)
            except Exception:
                result = None
            if result is not None:
                break
            time.sleep(0.3 * (attempt + 1))

        if result is None:
            raise RuntimeError("MetaTrader 5 order_send failed for modify.")

        data = result._asdict()
        if "order" not in data:
            for k in ("deal", "ticket"):
                if k in data:
                    data["order"] = data[k]
                    break
        return data


def to_utc_datetime(timestamp: int) -> datetime:
    return datetime.fromtimestamp(timestamp, tz=timezone.utc)


    def get_history_deals(self, start_time: datetime | None = None, end_time: datetime | None = None) -> list[dict[str, Any]]:
        """Return recent history deals as list of dicts. Best-effort; returns [] if MT5 API not available."""
        if self._mt5 is None:
            raise RuntimeError("MetaTrader5 client not initialized.")

        try:
            if hasattr(self._mt5, "history_deals_get"):
                if start_time is None:
                    # default: last 7 days
                    from datetime import timedelta

                    end = datetime.now(timezone.utc)
                    start = end - timedelta(days=7)
                else:
                    start = start_time
                    end = end_time or datetime.now(timezone.utc)

                deals = self._mt5.history_deals_get(start, end)
                if deals is None:
                    return []
                return [d._asdict() for d in deals]
        except Exception:
            return []

        return []

    def get_deal_by_ticket(self, ticket: int) -> dict[str, Any] | None:
        """Best-effort: search recent history deals for a matching ticket/order id."""
        try:
            deals = self.get_history_deals()
            for d in deals:
                # common fields: ticket, order, deal
                for k in ("ticket", "order", "deal"):
                    if k in d and d.get(k) == ticket:
                        return d
        except Exception:
            return None
        return None
