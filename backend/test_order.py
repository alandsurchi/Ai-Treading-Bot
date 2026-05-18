"""
Try to place a real test order and see the exact MT5 error.
"""
import MetaTrader5 as mt5

mt5.initialize()

symbol = "GBPUSD"
mt5.symbol_select(symbol, True)
tick = mt5.symbol_info_tick(symbol)
info = mt5.symbol_info(symbol)

print(f"Bid: {tick.bid}, Ask: {tick.ask}")
print(f"Trade mode: {info.trade_mode}")  # 0=disabled,1=long only,2=short only,4=full
print(f"Trade tick size: {info.trade_tick_size}")
print(f"Volume min: {info.volume_min}, step: {info.volume_step}")
print(f"Filling mode: {info.filling_mode}")  # bitmask: 1=FOK, 2=IOC

# Try FOK filling first
request = {
    "action": mt5.TRADE_ACTION_DEAL,
    "symbol": symbol,
    "volume": 0.01,
    "type": mt5.ORDER_TYPE_SELL,
    "price": float(tick.bid),
    "deviation": 20,
    "magic": 20260512,
    "comment": "ApexAI test",
    "type_time": mt5.ORDER_TIME_GTC,
    "type_filling": mt5.ORDER_FILLING_IOC,
}

print("\nSending ORDER_FILLING_IOC order...")
result = mt5.order_send(request)
if result:
    print(f"Retcode: {result.retcode}")
    print(f"Comment: {result.comment}")
    print(f"Order: {result.order}")
    if result.retcode == mt5.TRADE_RETCODE_DONE:
        print("SUCCESS! Order placed.")
    else:
        print(f"FAILED: {result.comment} (code {result.retcode})")
        # Try FOK
        request["type_filling"] = mt5.ORDER_FILLING_FOK
        print("\nRetrying with ORDER_FILLING_FOK...")
        result2 = mt5.order_send(request)
        if result2:
            print(f"FOK Retcode: {result2.retcode}, Comment: {result2.comment}")
        # Try Return
        request["type_filling"] = mt5.ORDER_FILLING_RETURN
        print("\nRetrying with ORDER_FILLING_RETURN...")
        result3 = mt5.order_send(request)
        if result3:
            print(f"RETURN Retcode: {result3.retcode}, Comment: {result3.comment}")
else:
    print("order_send returned None:", mt5.last_error())

mt5.shutdown()
