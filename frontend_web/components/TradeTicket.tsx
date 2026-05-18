"use client";

import { useEffect, useMemo, useState } from "react";

import type { Account } from "../types/api";
import { useExecuteOrder } from "../hooks/useExecuteOrder";
import { useMarketStream } from "../hooks/useMarketStream";
import { useToast } from "./ToastProvider";

const SIDES = ["buy", "sell"];
const MODES = ["demo", "live"];
const MAX_NOTIONAL = 200000;
const MAX_SPREAD = 1.5;
const MAX_SLIPPAGE = 1.0;

export default function TradeTicket({ accounts }: { accounts: Account[] }) {
  const { push } = useToast();
  const tradeMutation = useExecuteOrder();
  const stream = useMarketStream();

  const [accountId, setAccountId] = useState<number | "">("");
  const [symbol, setSymbol] = useState("XAUUSD");
  const [side, setSide] = useState("buy");
  const [quantity, setQuantity] = useState(0.1);
  const [entryPrice, setEntryPrice] = useState(2350);
  const [spread, setSpread] = useState(0.6);
  const [slippage, setSlippage] = useState(0.2);
  const [mode, setMode] = useState("demo");
  const [sl, setSl] = useState<number | "">("");
  const [tp, setTp] = useState<number | "">("");
  const [confirming, setConfirming] = useState(false);

  const notional = useMemo(() => quantity * entryPrice, [entryPrice, quantity]);
  const exceedsNotional = notional > MAX_NOTIONAL;
  const exceedsSpread = spread > MAX_SPREAD;
  const exceedsSlippage = slippage > MAX_SLIPPAGE;

  useEffect(() => {
    if (!accountId && accounts.length > 0) {
      setAccountId(accounts[0].id);
    }
  }, [accountId, accounts]);

  useEffect(() => {
    if (stream.lastMessage?.type !== "execution") {
      return;
    }

    if (stream.lastMessage.status === "failed") {
      push({
        title: "Execution update",
        description: stream.lastMessage.reason ?? "Execution failed.",
        tone: "error"
      });
      return;
    }

    if (stream.lastMessage.status) {
      push({
        title: "Execution update",
        description: `${stream.lastMessage.symbol ?? "Order"} ${
          stream.lastMessage.status
        } (id ${stream.lastMessage.trade_id ?? "--"}).`,
        tone: "success"
      });
    }
  }, [push, stream.lastMessage]);

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!accountId) {
      push({
        title: "Select an account",
        description: "Create an account before submitting trades.",
        tone: "error"
      });
      return;
    }

    if (exceedsNotional) {
      push({
        title: "Risk limit exceeded",
        description: `Notional ${notional.toFixed(2)} exceeds limit ${MAX_NOTIONAL}.`,
        tone: "error"
      });
      return;
    }

    if (exceedsSpread) {
      push({
        title: "Spread too wide",
        description: `Spread ${spread.toFixed(2)} exceeds limit ${MAX_SPREAD}.`,
        tone: "error"
      });
      return;
    }

    if (exceedsSlippage) {
      push({
        title: "Slippage too high",
        description: `Slippage ${slippage.toFixed(2)} exceeds limit ${MAX_SLIPPAGE}.`,
        tone: "error"
      });
      return;
    }

    setConfirming(true);
  };

  const handleConfirm = () => {
    if (!accountId) {
      return;
    }

    tradeMutation.mutate(
      {
        account_id: Number(accountId),
        symbol: symbol.toUpperCase(),
        side,
        quantity,
        entry_price: entryPrice,
        spread,
        slippage,
        mode,
        stop_loss: sl !== "" ? Number(sl) : undefined,
        take_profit: tp !== "" ? Number(tp) : undefined
      },
      {
        onSuccess: (result) => {
          if (result.accepted) {
            push({
              title: "Order queued",
              description: `${symbol.toUpperCase()} ${side} ${result.status} (id ${result.trade_id ?? "--"}).`,
              tone: "success"
            });
          } else {
            push({
              title: "Order rejected",
              description: result.reason ?? "Risk check failed.",
              tone: "error"
            });
          }
          setConfirming(false);
        },
        onError: (error: Error) => {
          push({
            title: "Order failed",
            description: error.message,
            tone: "error"
          });
          setConfirming(false);
        }
      }
    );
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-3xl border border-ink/10 bg-white/80 p-6"
    >
      <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
        Manual Trade Ticket
      </p>
      <p className="mt-2 text-sm text-ink/70">
        Submit a trade record into the execution queue (demo-safe).
      </p>

      <div className="mt-5 grid gap-4">
        <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
          Account
          <select
            value={accountId}
            onChange={(event) => setAccountId(Number(event.target.value))}
            className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
          >
            {accounts.length === 0 ? (
              <option value="">No accounts</option>
            ) : (
              accounts.map((account) => (
                <option key={account.id} value={account.id}>
                  {account.name} ({account.environment})
                </option>
              ))
            )}
          </select>
        </label>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Symbol
            <input
              value={symbol}
              onChange={(event) => setSymbol(event.target.value)}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
          </label>
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Side
            <select
              value={side}
              onChange={(event) => setSide(event.target.value)}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            >
              {SIDES.map((item) => (
                <option key={item} value={item}>
                  {item.toUpperCase()}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Quantity
            <input
              type="number"
              step="0.01"
              min={0.01}
              value={quantity}
              onChange={(event) => setQuantity(Number(event.target.value))}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
          </label>
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Entry Price
            <input
              type="number"
              step="0.01"
              min={0}
              value={entryPrice}
              onChange={(event) => setEntryPrice(Number(event.target.value))}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Spread
            <input
              type="number"
              step="0.01"
              min={0}
              value={spread}
              onChange={(event) => setSpread(Number(event.target.value))}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
            <span className="mt-1 block text-[10px] text-ink/40">
              Max {MAX_SPREAD}
            </span>
          </label>
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Slippage
            <input
              type="number"
              step="0.01"
              min={0}
              value={slippage}
              onChange={(event) => setSlippage(Number(event.target.value))}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
            <span className="mt-1 block text-[10px] text-ink/40">
              Max {MAX_SLIPPAGE}
            </span>
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Stop Loss
            <input
              type="number"
              step="0.01"
              value={sl}
              onChange={(event) => setSl(event.target.value === "" ? "" : Number(event.target.value))}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
          </label>
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Take Profit
            <input
              type="number"
              step="0.01"
              value={tp}
              onChange={(event) => setTp(event.target.value === "" ? "" : Number(event.target.value))}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            />
          </label>
          <label className="text-xs uppercase tracking-[0.3em] text-ink/50">
            Mode
            <select
              value={mode}
              onChange={(event) => setMode(event.target.value)}
              className="mt-2 w-full rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm text-ink"
            >
              {MODES.map((item) => (
                <option key={item} value={item}>
                  {item.toUpperCase()}
                </option>
              ))}
            </select>
            <span className="mt-1 block text-[10px] text-ink/40">
              Locked by backend
            </span>
          </label>
        </div>
      </div>

      <button
        type="submit"
        disabled={tradeMutation.isPending}
        className="mt-6 w-full rounded-full bg-night px-6 py-3 text-sm font-semibold text-mist shadow-lg disabled:cursor-not-allowed disabled:bg-night/70"
      >
        {tradeMutation.isPending ? "Submitting trade..." : "Submit trade"}
      </button>

      {confirming && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-night/40 px-6">
          <div className="w-full max-w-md rounded-3xl bg-white p-6 shadow-[0_30px_60px_rgba(17,24,39,0.25)]">
            <p className="text-xs uppercase tracking-[0.3em] text-ink/50">
              Confirm execution
            </p>
            <h3 className="mt-3 text-xl font-semibold text-ink">
              {symbol.toUpperCase()} {side.toUpperCase()}
            </h3>
            <div className="mt-4 space-y-2 text-sm text-ink/70">
              <div className="flex items-center justify-between">
                <span>Quantity</span>
                <span>{quantity}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Entry price</span>
                <span>{entryPrice}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Notional</span>
                <span>{notional.toFixed(2)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Spread</span>
                <span>{spread.toFixed(2)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Slippage</span>
                <span>{slippage.toFixed(2)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>Mode</span>
                <span>{mode.toUpperCase()}</span>
              </div>
            </div>
            <div className="mt-6 flex gap-3">
              <button
                type="button"
                onClick={() => setConfirming(false)}
                className="flex-1 rounded-full border border-ink/20 px-4 py-2 text-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleConfirm}
                className="flex-1 rounded-full bg-night px-4 py-2 text-sm text-mist"
              >
                Confirm
              </button>
            </div>
          </div>
        </div>
      )}
    </form>
  );
}
