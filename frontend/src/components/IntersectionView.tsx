import type { IntersectionState, RunStatic } from "../api/types";
import { useTheme } from "../theme/ThemeContext";
import { movementLabel, occupancyColor, splitMovement } from "../utils/format";

const SIZE = 400;
const MID = SIZE / 2;
const LANE = 13;
const LO = MID - 3 * LANE - 1;
const HI = MID + 3 * LANE + 1;
type Side = "west" | "east" | "north" | "south";
const SIDES: Side[] = ["west", "east", "north", "south"];

// Same approach placement as the mock camera (vision/sources.py) so both views match.
const KNOWN_SIDES: Record<string, Record<string, Side>> = {
  "4way": { E0: "west", "-E1": "east", E2: "north", "-E3": "south" },
  "3way": { E0: "west", "-E1": "east", E2: "south" },
};

const EMERGENCY_STROKE = "#38bdf8";

interface Lane {
  movement: string;
  side: Side;
  rect: { x: number; y: number; w: number; h: number };
  stop: { x: number; y: number };
}

export function sideForEdges(scenario: string, edges: string[]): Record<string, Side> {
  const known = KNOWN_SIDES[scenario] ?? {};
  const result: Record<string, Side> = {};
  const free = SIDES.filter((side) => !Object.values(known).includes(side));
  for (const edge of edges) result[edge] = known[edge] ?? free.shift() ?? "west";
  return result;
}

export function layoutLanes(staticInfo: RunStatic): Lane[] {
  const edges = [...new Set(staticInfo.movements.map((m) => splitMovement(m).edge))];
  const sides = sideForEdges(staticInfo.scenario, edges);
  return staticInfo.movements.map((movement) => {
    const { edge, turn } = splitMovement(movement);
    const side = sides[edge];
    const slot = Math.max(0, "lsr".indexOf(turn));
    let rect;
    if (side === "west") rect = { x: 0, y: MID + slot * LANE, w: LO, h: LANE };
    else if (side === "east") rect = { x: HI, y: MID - (slot + 1) * LANE, w: SIZE - HI, h: LANE };
    else if (side === "north") rect = { x: MID - (slot + 1) * LANE, y: 0, w: LANE, h: LO };
    else rect = { x: MID + slot * LANE, y: HI, w: LANE, h: SIZE - HI };
    const cx = rect.x + rect.w / 2;
    const cy = rect.y + rect.h / 2;
    const stop =
      side === "west" ? { x: LO - 6, y: cy } : side === "east" ? { x: HI + 6, y: cy } : side === "north" ? { x: cx, y: LO - 6 } : { x: cx, y: HI + 6 };
    return { movement, side, rect, stop };
  });
}

export default function IntersectionView({ staticInfo, state, phaseId }: {
  staticInfo: RunStatic;
  state: IntersectionState | null;
  phaseId: number | null;
}) {
  const { theme } = useTheme();
  const isDark = theme === "dark";
  const bg = isDark ? "#0b1120" : "#f1f5f9";
  const gridColor = isDark ? "rgba(148,163,184,0.08)" : "rgba(100,116,139,0.12)";
  const road = isDark ? "#1e293b" : "#cbd5e1";
  const roadLine = isDark ? "#475569" : "#94a3b8";
  const labelColor = isDark ? "#cbd5e1" : "#334155";
  const centerFill = isDark ? "#0f172a" : "#ffffff";
  const centerStroke = isDark ? "#38bdf8" : "#0284c7";
  const accidentStroke = isDark ? "#f8fafc" : "#0f172a";

  const lanes = layoutLanes(staticInfo);
  const green = new Set(phaseId == null ? [] : staticInfo.phase_movements[String(phaseId)] ?? []);
  const permissive = new Set(phaseId == null ? [] : staticInfo.permissive_movements?.[String(phaseId)] ?? []);
  const emergency = new Map((state?.emergency_vehicles ?? []).map((v) => [v.movement_id, v]));
  const accidentMovements = new Set((state?.accidents ?? []).filter((a) => a.inserted).flatMap((a) => a.affected_movements));
  const sidesUsed = new Set(lanes.map((l) => l.side));
  const edgeLabels = new Map<string, Lane>();
  for (const lane of lanes) {
    const edge = splitMovement(lane.movement).edge;
    if (!edgeLabels.has(edge) || splitMovement(lane.movement).turn === "s") edgeLabels.set(edge, lane);
  }

  return (
    <svg viewBox={`0 0 ${SIZE} ${SIZE}`} className="h-auto w-full max-w-[400px]" role="img" aria-label="Sơ đồ nút giao">
      <defs>
        <pattern id="intersection-grid" width="20" height="20" patternUnits="userSpaceOnUse">
          <path d="M 20 0 L 0 0 0 20" fill="none" stroke={gridColor} strokeWidth="1" />
        </pattern>
      </defs>
      <rect width={SIZE} height={SIZE} rx={12} fill={bg} stroke={isDark ? "rgba(148,163,184,0.18)" : "#e2e8f0"} />
      <rect width={SIZE} height={SIZE} rx={12} fill="url(#intersection-grid)" />

      {(sidesUsed.has("west") || sidesUsed.has("east")) && <rect x={0} y={LO} width={SIZE} height={HI - LO} fill={road} />}
      {sidesUsed.has("north") && <rect x={LO} y={0} width={HI - LO} height={MID} fill={road} />}
      {sidesUsed.has("south") && <rect x={LO} y={MID} width={HI - LO} height={MID} fill={road} />}
      <rect x={LO} y={LO} width={HI - LO} height={HI - LO} fill={road} />

      {/* Center dashed lane dividers */}
      {sidesUsed.has("west") && <line x1={0} y1={MID} x2={LO} y2={MID} stroke={roadLine} strokeDasharray="5 5" />}
      {sidesUsed.has("east") && <line x1={HI} y1={MID} x2={SIZE} y2={MID} stroke={roadLine} strokeDasharray="5 5" />}
      {sidesUsed.has("north") && <line x1={MID} y1={0} x2={MID} y2={LO} stroke={roadLine} strokeDasharray="5 5" />}
      {sidesUsed.has("south") && <line x1={MID} y1={HI} x2={MID} y2={SIZE} stroke={roadLine} strokeDasharray="5 5" />}

      <rect x={MID - 32} y={MID - 14} width={64} height={28} rx={6} fill={centerFill} stroke={centerStroke} strokeWidth={1.5} />
      <text x={MID} y={MID + 4.5} textAnchor="middle" fontSize={12} fontWeight={700} fontFamily="monospace" fill={isDark ? "#f8fafc" : "#0f172a"}>
        {phaseId == null ? "–" : `Pha ${phaseId}`}
      </text>

      {lanes.map((lane) => {
        const value = state?.occupancy[lane.movement];
        const unknown = state != null && value == null;
        const isGreen = green.has(lane.movement);
        const hasEmergency = emergency.has(lane.movement);
        const hasAccident = accidentMovements.has(lane.movement);
        const notes = [hasEmergency && "có xe ưu tiên", hasAccident && "có sự cố"].filter(Boolean).join(", ");
        return (
          <g key={lane.movement} data-emergency={hasEmergency || undefined} data-accident={hasAccident || undefined}>
            <title>
              {`${movementLabel(lane.movement)} (${lane.movement}): ${value == null ? "không có dữ liệu" : value.toFixed(1) + "%"}${notes ? ", " + notes : ""}`}
            </title>
            <rect
              x={lane.rect.x + 1}
              y={lane.rect.y + 1}
              width={lane.rect.w - 2}
              height={lane.rect.h - 2}
              rx={2}
              fill={occupancyColor(value)}
              opacity={state ? (isDark ? 0.8 : 0.85) : 0.22}
            />
            {hasEmergency && (
              <rect
                x={lane.rect.x + 1}
                y={lane.rect.y + 1}
                width={lane.rect.w - 2}
                height={lane.rect.h - 2}
                rx={2}
                fill="none"
                stroke={EMERGENCY_STROKE}
                strokeWidth={2.5}
              />
            )}
            {hasAccident && (
              <rect
                x={lane.rect.x + 2}
                y={lane.rect.y + 2}
                width={lane.rect.w - 4}
                height={lane.rect.h - 4}
                rx={2}
                fill="none"
                stroke={accidentStroke}
                strokeWidth={2}
                strokeDasharray="5 3"
              />
            )}
            {unknown && (
              <text x={lane.rect.x + lane.rect.w / 2} y={lane.rect.y + lane.rect.h / 2 + 4} textAnchor="middle" fontSize={10} fontWeight={700} fill={isDark ? "#f8fafc" : "#0f172a"}>
                ?
              </text>
            )}
            <circle
              cx={lane.stop.x}
              cy={lane.stop.y}
              r={4.5}
              stroke={isDark ? "#0b1120" : "#ffffff"}
              strokeWidth={1.5}
              fill={isGreen ? (permissive.has(lane.movement) ? "#86efac" : "#10b981") : "#ef4444"}
            />
          </g>
        );
      })}

      {[...edgeLabels.entries()].map(([edge, lane]) => {
        const offset = 30;
        const pos =
          lane.side === "west" ? { x: 30, y: LO - 10 } :
          lane.side === "east" ? { x: SIZE - 30, y: HI + 18 } :
          lane.side === "north" ? { x: HI + offset - 14, y: 24 } :
          { x: LO - offset + 10, y: SIZE - 16 };
        return (
          <text key={edge} x={pos.x} y={pos.y} textAnchor="middle" fontSize={11} fontWeight={600} fontFamily="monospace" fill={labelColor}>
            {edge}
          </text>
        );
      })}
    </svg>
  );
}
