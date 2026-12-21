import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { IntersectionState } from "../api/types";
import { useTheme } from "../theme/ThemeContext";
import { formatSimTime, phaseSums } from "../utils/format";

const COLORS = ["#38bdf8", "#10b981", "#f59e0b", "#a78bfa", "#f43f5e", "#22d3ee"];

/** Summed occupancy of each phase's movements over time, plus the chosen phase. */
export default function PhaseChart({ history, phaseMovements, height = 220 }: {
  history: { state: IntersectionState; phase_id: number | null }[];
  phaseMovements: Record<string, string[]>;
  height?: number;
}) {
  const { theme } = useTheme();
  const isDark = theme === "dark";
  const gridColor = isDark ? "rgba(148,163,184,0.12)" : "#e2e8f0";
  const axisColor = isDark ? "#94a3b8" : "#475569";
  const tooltipBg = isDark ? "#0f172a" : "#ffffff";
  const tooltipBorder = isDark ? "#334155" : "#e2e8f0";
  const tooltipText = isDark ? "#e2e8f0" : "#0f172a";

  const phases = Object.keys(phaseMovements);
  const data = history.map(({ state, phase_id }) => ({
    t: state.sim_time,
    chosen: phase_id,
    ...Object.fromEntries(Object.entries(phaseSums(phaseMovements, state.occupancy)).map(([p, v]) => [`p${p}`, v])),
  }));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 5, right: 8, bottom: 0, left: -12 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
        <XAxis dataKey="t" tickFormatter={(t: number) => formatSimTime(t)} fontSize={11} tick={{ fill: axisColor }} stroke={gridColor} />
        <YAxis fontSize={11} tick={{ fill: axisColor }} stroke={gridColor} />
        <Tooltip
          contentStyle={{ backgroundColor: tooltipBg, borderColor: tooltipBorder, borderRadius: 8, fontSize: 12 }}
          labelStyle={{ color: tooltipText, fontWeight: 600 }}
          itemStyle={{ color: tooltipText }}
          labelFormatter={(t) => `t = ${formatSimTime(Number(t))}`}
          formatter={(value, name) => [String(value), name === "chosen" ? "Pha chọn" : `Pha ${String(name).slice(1)}`]}
        />
        <Legend formatter={(name: string) => (name === "chosen" ? "Pha chọn" : `Pha ${name.slice(1)} (tổng %)`)} wrapperStyle={{ fontSize: 11, color: axisColor }} />
        {phases.map((p, i) => (
          <Line key={p} type="monotone" dataKey={`p${p}`} stroke={COLORS[i % COLORS.length]} dot={false} strokeWidth={2} isAnimationActive={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
