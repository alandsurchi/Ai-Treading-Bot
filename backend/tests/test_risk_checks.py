from app.risk_management.checks import evaluate_order_risk
from app.schemas.execution import ExecutionOrderRequest


def test_kill_switch_blocks():
    payload = ExecutionOrderRequest(
        account_id=1,
        symbol="XAUUSD",
        side="buy",
        quantity=0.1,
        entry_price=2000,
        slippage=0.5,
        mode="demo",
    )
    ok, reason, _ = evaluate_order_risk(payload, kill_switch_enabled=True)
    assert ok is False
    assert reason == "Kill switch enabled."
