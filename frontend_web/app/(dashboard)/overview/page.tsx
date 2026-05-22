"use client"
import { useEffect, useState } from "react"

type Trade = {
  id: number
  symbol: string
  side: string
  quantity: number
  entry_price: number
  status: string
  opened_at: string | null
  closed_at: string | null
  pnl: number | null
}

export default function DashboardOverview() {
  const [trades, setTrades] = useState<Trade[]>([])
  useEffect(() => {
    const api = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000") + "/api/public/trades"
    fetch(api)
      .then((r) => r.json())
      .then(setTrades)
      .catch(() => setTrades([]))
  }, [])

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Minimal Dashboard — Recent Trades</h1>
      <div className="overflow-auto">
        <table className="w-full table-auto border-collapse">
          <thead>
            <tr>
              <th className="border px-2 py-1">ID</th>
              <th className="border px-2 py-1">Symbol</th>
              <th className="border px-2 py-1">Side</th>
              <th className="border px-2 py-1">Qty</th>
              <th className="border px-2 py-1">Entry</th>
              <th className="border px-2 py-1">Status</th>
              <th className="border px-2 py-1">P&L</th>
              <th className="border px-2 py-1">Opened</th>
            </tr>
          </thead>
          <tbody>
            {trades.map((t) => (
              <tr key={t.id}>
                <td className="border px-2 py-1">{t.id}</td>
                <td className="border px-2 py-1">{t.symbol}</td>
                <td className="border px-2 py-1">{t.side}</td>
                <td className="border px-2 py-1">{t.quantity}</td>
                <td className="border px-2 py-1">{t.entry_price}</td>
                <td className="border px-2 py-1">{t.status}</td>
                <td className="border px-2 py-1">{t.pnl ?? "—"}</td>
                <td className="border px-2 py-1">{t.opened_at ? new Date(t.opened_at).toLocaleString() : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
