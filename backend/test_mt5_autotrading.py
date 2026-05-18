"""
Test if MT5 autotrading is enabled and show account info.
"""
import MetaTrader5 as mt5

mt5.initialize()
info = mt5.account_info()
if info:
    print("=== MT5 ACCOUNT INFO ===")
    print(f"Login: {info.login}")
    print(f"Name: {info.name}")
    print(f"Server: {info.server}")
    print(f"Balance: {info.balance}")
    print(f"Equity: {info.equity}")
    print(f"Trade allowed: {info.trade_allowed}")
    print(f"Trade expert: {info.trade_expert}")
    print()
    if not info.trade_allowed:
        print("❌ TRADE_ALLOWED is FALSE")
        print("   → In MT5 terminal: Tools → Options → Expert Advisors → check 'Allow automated trading'")
    if not info.trade_expert:
        print("❌ TRADE_EXPERT is FALSE")
        print("   → In MT5 toolbar: click the AutoTrading button (robot icon) to make it GREEN")
    if info.trade_allowed and info.trade_expert:
        print("✅ AutoTrading is ENABLED — trades can execute!")
else:
    err = mt5.last_error()
    print(f"Could not get account info: {err}")
    print("Is MetaTrader 5 terminal open?")
mt5.shutdown()
