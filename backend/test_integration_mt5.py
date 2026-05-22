import os
import pytest

from app.market_data.mt5_client import MT5Client


@pytest.mark.skipif(os.environ.get("RUN_MT5_TESTS") != "1", reason="Integration MT5 tests disabled")
def test_mt5_connect_and_positions():
    client = MT5Client()
    client.connect()
    positions = client.get_positions()
    assert isinstance(positions, list)
    client.shutdown()
