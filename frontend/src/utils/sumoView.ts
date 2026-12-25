import type { FrameVehicle, NetGeometry, Point, StepFrame, VehicleKind } from "../api/types";

/** One SUMO second lasts this long on screen when the view keeps up with the run. */
export const FRAME_MS = 1000;
/** Shortest time per frame when catching up on a backlog (a fast Max-Pressure run sends many at once). */
export const MIN_FRAME_MS = 60;
/** Backlog (in frames) that is played at normal speed; a larger one is played faster. */
export const CATCH_UP_AFTER = 3;
/** Vehicles are moved smoothly only between consecutive SUMO seconds, and only over a plausible distance. */
export const MAX_GAP_S = 1.5;
export const MAX_STEP_M = 40;

/** Half-width (m) of the default view around the signalised junction: the queues, not the whole map. */
export const FOCUS_RADIUS = 65;

/** Bounds of a square around the junction of the traffic light (falls back to the whole network). */
export function focusBounds(geometry: NetGeometry, radius = FOCUS_RADIUS): NetGeometry["bounds"] {
  const junction = geometry.junctions.find((j) => j.id === geometry.tls_id);
  if (!junction || junction.shape.length === 0) return geometry.bounds;
  const cx = junction.shape.reduce((sum, p) => sum + p[0], 0) / junction.shape.length;
  const cy = junction.shape.reduce((sum, p) => sum + p[1], 0) / junction.shape.length;
  return [cx - radius, cy - radius, cx + radius, cy + radius];
}

export interface Transform {
  scale: number; // pixels per metre
  ox: number;
  oy: number;
  ymax: number;
  xmin: number;
}

/** Fit the network bounds into a width × height canvas (SUMO y points up, canvas y points down). */
export function fitTransform(bounds: NetGeometry["bounds"], width: number, height: number, padding = 12): Transform {
  const [xmin, ymin, xmax, ymax] = bounds;
  const w = Math.max(xmax - xmin, 1);
  const h = Math.max(ymax - ymin, 1);
  const scale = Math.max(Math.min((width - 2 * padding) / w, (height - 2 * padding) / h), 0.01);
  return { scale, xmin, ymax, ox: (width - w * scale) / 2, oy: (height - h * scale) / 2 };
}

export function toScreen(t: Transform, [x, y]: Point): Point {
  return [t.ox + (x - t.xmin) * t.scale, t.oy + (t.ymax - y) * t.scale];
}

/** Time a frame stays on screen: real time when in step with SUMO, faster when frames pile up. */
export function frameDuration(queued: number): number {
  return Math.max(MIN_FRAME_MS, FRAME_MS / Math.max(1, queued / CATCH_UP_AFTER));
}

export interface Player {
  prev: StepFrame | null;
  curr: StepFrame | null;
  startedAt: number;
  duration: number;
}

export const idlePlayer: Player = { prev: null, curr: null, startedAt: 0, duration: FRAME_MS };

/** Move to the next queued frame once the current one has been shown long enough (takes it from `queue`). */
export function advance(player: Player, queue: StepFrame[], now: number): Player {
  if (queue.length === 0) return player;
  if (player.curr && now - player.startedAt < player.duration) return player;
  const next = queue.shift() as StepFrame;
  const restarted = player.curr !== null && next.sim_time < player.curr.sim_time; // a new run
  return { prev: restarted ? null : player.curr, curr: next, startedAt: now, duration: frameDuration(queue.length) };
}

function lerpAngle(a: number, b: number, t: number): number {
  const diff = ((((b - a) % 360) + 540) % 360) - 180;
  return a + diff * t;
}

/** Vehicles of `curr` moved part-way (t in 0..1) from where they were in `prev`, for smooth motion. */
export function interpolate(prev: StepFrame | null, curr: StepFrame, t: number): FrameVehicle[] {
  // frames dropped from a backlog leave a gap: moving across it would draw vehicles off the road
  if (!prev || t >= 1 || curr.sim_time - prev.sim_time > MAX_GAP_S) return curr.vehicles;
  const before = new Map(prev.vehicles.map((v) => [v[0], v]));
  const k = Math.max(0, t);
  return curr.vehicles.map((v) => {
    const old = before.get(v[0]);
    if (!old || Math.hypot(v[1] - old[1], v[2] - old[2]) > MAX_STEP_M) return v;
    return [v[0], old[1] + (v[1] - old[1]) * k, old[2] + (v[2] - old[2]) * k, lerpAngle(old[3], v[3], k), v[4], v[5]];
  });
}

/** SUMO signal characters: G/g green (g = must yield), y/Y yellow, u red-yellow, r/R red, o/O off. */
export function signalColor(state: string | undefined): string {
  switch (state) {
    case "G":
      return "#16a34a";
    case "g":
      return "#4ade80";
    case "y":
    case "Y":
    case "u":
      return "#facc15";
    case "r":
    case "R":
    case "s":
      return "#dc2626";
    default:
      return "#94a3b8";
  }
}

export const VEHICLE_STYLE: Record<VehicleKind, { color: string; width: number; label: string }> = {
  car: { color: "#f8fafc", width: 1.8, label: "Ô tô" },
  motorcycle: { color: "#38bdf8", width: 0.8, label: "Xe máy" },
  bus: { color: "#a78bfa", width: 2.5, label: "Xe buýt" },
  truck: { color: "#f97316", width: 2.4, label: "Xe tải" },
  emergency: { color: "#ef4444", width: 2.0, label: "Xe ưu tiên" },
  obstacle: { color: "#1f2937", width: 1.8, label: "Xe sự cố / vật cản" },
};

export interface SignalBar {
  from: Point;
  to: Point;
  state: string | undefined;
}

/** One coloured bar per signal link across the end (stop line) of its incoming lane, split like SUMO-GUI. */
export function signalBars(geometry: NetGeometry, tlsState: string, t: Transform): SignalBar[] {
  const lanes = new Map(geometry.lanes.map((lane) => [lane.id, lane]));
  const byLane = new Map<string, number[]>();
  for (const link of geometry.links) {
    if (!lanes.has(link.lane)) continue; // pedestrian crossings start inside the junction
    byLane.set(link.lane, [...(byLane.get(link.lane) ?? []), link.index]);
  }
  const bars: SignalBar[] = [];
  for (const [laneId, indices] of byLane) {
    const lane = lanes.get(laneId);
    if (!lane || lane.shape.length < 2) continue;
    const [x1, y1] = toScreen(t, lane.shape[lane.shape.length - 1]);
    const [x0, y0] = toScreen(t, lane.shape[lane.shape.length - 2]);
    const span = Math.hypot(x1 - x0, y1 - y0) || 1;
    const [nx, ny] = [-(y1 - y0) / span, (x1 - x0) / span]; // across the lane
    const half = (lane.width * t.scale) / 2;
    const part = (2 * half) / indices.length;
    indices.forEach((index, i) => {
      const a = -half + i * part;
      bars.push({
        from: [x1 + nx * a, y1 + ny * a],
        to: [x1 + nx * (a + part), y1 + ny * (a + part)],
        state: tlsState[index],
      });
    });
  }
  return bars;
}
