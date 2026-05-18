"use client";

import {
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

type ChartPoint = {
  name: string;
  value: number;
};

const fallbackData: ChartPoint[] = [
  { name: "Mon", value: 0.8 },
  { name: "Tue", value: 1.6 },
  { name: "Wed", value: 1.2 },
  { name: "Thu", value: 2.4 },
  { name: "Fri", value: 2.1 }
];

type AnalyticsChartProps = {
  data?: ChartPoint[];
};

export default function AnalyticsChart({ data }: AnalyticsChartProps) {
  const series = data && data.length > 0 ? data : fallbackData;
  return (
    <div className="h-[280px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={series} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
          <XAxis dataKey="name" axisLine={false} tickLine={false} />
          <YAxis axisLine={false} tickLine={false} />
          <Tooltip
            contentStyle={{
              background: "#111827",
              borderRadius: 12,
              border: "none",
              color: "#fff"
            }}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke="#2a9d8f"
            strokeWidth={3}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
