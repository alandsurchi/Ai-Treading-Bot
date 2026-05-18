import MetaTrader5 as mt5

def test():
    mt5.initialize()
    tick = mt5.symbol_info_tick("EURUSD")
    print("Tick type:", type(tick))
    if tick:
        print("Tick dict:", tick._asdict() if hasattr(tick, "_asdict") else dict(tick._mapping) if hasattr(tick, "_mapping") else "No _asdict")
    
    rates = mt5.copy_rates_from_pos("EURUSD", mt5.TIMEFRAME_H1, 0, 5)
    print("Rates type:", type(rates))
    if rates is not None and len(rates) > 0:
        rate = rates[0]
        print("Rate type:", type(rate))
        print("Rate names:", rates.dtype.names if hasattr(rates, "dtype") else "No dtype")

if __name__ == "__main__":
    test()
