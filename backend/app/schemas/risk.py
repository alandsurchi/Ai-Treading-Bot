from pydantic import BaseModel


class RiskLimitsResponse(BaseModel):
    risk_max_notional: float
    risk_min_quantity: float
    risk_max_spread: float
    risk_max_slippage: float
    execution_mode: str
    kill_switch_enabled: bool
