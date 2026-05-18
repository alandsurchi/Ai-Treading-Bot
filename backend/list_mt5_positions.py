import MetaTrader5 as mt5

mt5.initialize()
positions = mt5.positions_get()
if positions is not None:
    print(f"Total open positions on MT5: {len(positions)}")
    for pos in positions:
        print(f"Ticket: {pos.ticket}, Symbol: {pos.symbol}, Type: {pos.type}, Volume: {pos.volume}, Price: {pos.price_open}")
else:
    print("No open positions or error:", mt5.last_error())
mt5.shutdown()
