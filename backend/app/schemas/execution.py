from pydantic import BaseModel, Field


class ExecutionOrderRequest(BaseModel):
    account_id: int = Field(gt=0)
    symbol: str = Field(min_length=1, max_length=20)
    side: str = Field(min_length=1, max_length=8)
    quantity: float = Field(gt=0)
    entry_price: float = Field(gt=0)
    spread: float | None = Field(default=None, ge=0)
    slippage: float | None = Field(default=None, ge=0)
    mode: str | None = Field(default="demo", max_length=10)
    stop_loss: float | None = Field(default=None, ge=0)
    take_profit: float | None = Field(default=None, ge=0)
    strategy_name: str | None = Field(default=None, max_length=64)
    confidence: int | None = Field(default=None, ge=0, le=100)
    reasoning: str | None = Field(default=None, max_length=4000)


class ExecutionOrderResponse(BaseModel):
    accepted: bool
    status: str
    reason: str | None = None
    trade_id: int | None = None
    notional: float | None = None
    mt5_order_id: int | None = None
    mt5_retcode: int | None = None
