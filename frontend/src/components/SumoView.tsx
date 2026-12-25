import { useEffect, useRef, useState, type MutableRefObject } from "react";
import type { FrameVehicle, NetGeometry, RunStatus, StepFrame } from "../api/types";
import { useTheme } from "../theme/ThemeContext";
import { formatSimTime } from "../utils/format";
import {
  VEHICLE_STYLE,
  advance,
  fitTransform,
  focusBounds,
  idlePlayer,
  interpolate,
  signalBars,
  signalColor,
  toScreen,
  type Player,
  type Transform,
} from "../utils/sumoView";

const MIN_HEIGHT = 300;
const MAX_HEIGHT = 480;
const FINAL: RunStatus[] = ["finished", "stopped", "failed"];

const PALETTE = {
  light: { ground: "#e7ebe4", road: "#4b5563", sidewalk: "#b8b2a7", text: "#1f2937", outline: "#111827" },
  dark: { ground: "#0b1220", road: "#3b4658", sidewalk: "#283244", text: "#e2e8f0", outline: "#020617" },
};
type Palette = (typeof PALETTE)["light"];

interface SumoViewProps {
  geometry: NetGeometry;
  frames: MutableRefObject<StepFrame[]>;
  status: RunStatus | null;
}

function polyline(ctx: CanvasRenderingContext2D, t: Transform, shape: NetGeometry["lanes"][number]["shape"]) {
  ctx.beginPath();
  shape.forEach((point, i) => {
    const [x, y] = toScreen(t, point);
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  });
}

function drawRoads(ctx: CanvasRenderingContext2D, geometry: NetGeometry, t: Transform, colors: Palette) {
  ctx.fillStyle = colors.road;
  for (const junction of geometry.junctions) {
    if (junction.shape.length < 3) continue;
    polyline(ctx, t, junction.shape);
    ctx.closePath();
    ctx.fill();
  }
  ctx.lineCap = "butt";
  ctx.lineJoin = "round";
  for (const lane of geometry.lanes) {
    if (lane.shape.length < 2) continue;
    polyline(ctx, t, lane.shape);
    ctx.strokeStyle = lane.sidewalk ? colors.sidewalk : colors.road;
    ctx.lineWidth = Math.max(lane.width * t.scale * 0.92, 1); // the 8 % gap shows the lane borders
    ctx.stroke();
  }
}

function drawVehicle(ctx: CanvasRenderingContext2D, t: Transform, vehicle: FrameVehicle, blink: boolean, colors: Palette) {
  const [, x, y, angle, kind, length] = vehicle;
  const style = VEHICLE_STYLE[kind] ?? VEHICLE_STYLE.car;
  const [sx, sy] = toScreen(t, [x, y]);
  const w = Math.max(style.width * t.scale, 2.5);
  const l = Math.max(length * t.scale, 4);
  ctx.save();
  ctx.translate(sx, sy);
  ctx.rotate((angle * Math.PI) / 180); // SUMO angles turn clockwise from north, like the canvas
  ctx.fillStyle = style.color;
  ctx.strokeStyle = kind === "obstacle" ? "#f97316" : colors.outline;
  ctx.lineWidth = 1;
  ctx.fillRect(-w / 2, 0, w, l); // (x, y) is the front bumper; the body extends backwards
  ctx.strokeRect(-w / 2, 0, w, l);
  if (kind === "emergency") {
    ctx.fillStyle = blink ? "#ffffff" : "#2563eb";
    ctx.fillRect(-w / 2, l * 0.3, w, Math.max(l * 0.15, 1.5));
  }
  ctx.restore();
}

/** SUMO seen from above, redrawn from step.frame data: roads, signal at each stop line, moving vehicles. */
export default function SumoView({ geometry, frames, status }: SumoViewProps) {
  const { theme } = useTheme();
  const box = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [size, setSize] = useState({ width: 640, height: 420 });
  const [hasFrames, setHasFrames] = useState(false);
  const [whole, setWhole] = useState(false);
  const bounds = whole ? geometry.bounds : focusBounds(geometry);
  const [xmin, ymin, xmax, ymax] = bounds;

  useEffect(() => {
    const element = box.current;
    if (!element) return;
    const ratio = (ymax - ymin) / Math.max(xmax - xmin, 1);
    const measure = () => {
      const width = Math.max(element.clientWidth, 200);
      setSize({ width, height: Math.round(Math.min(MAX_HEIGHT, Math.max(MIN_HEIGHT, width * ratio))) });
    };
    measure();
    if (typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [xmin, ymin, xmax, ymax]);

  useEffect(() => {
    const ctx = canvas.current?.getContext("2d");
    if (!ctx || !canvas.current) return;
    const colors = PALETTE[theme];
    const dpr = window.devicePixelRatio || 1;
    canvas.current.width = Math.round(size.width * dpr);
    canvas.current.height = Math.round(size.height * dpr);
    const t = fitTransform([xmin, ymin, xmax, ymax], size.width, size.height);
    const roads = document.createElement("canvas"); // the network never changes: draw it once per size/theme
    roads.width = canvas.current.width;
    roads.height = canvas.current.height;
    const roadCtx = roads.getContext("2d");
    if (roadCtx) {
      roadCtx.scale(dpr, dpr);
      roadCtx.fillStyle = colors.ground;
      roadCtx.fillRect(0, 0, size.width, size.height);
      drawRoads(roadCtx, geometry, t, colors);
    }

    let player: Player = idlePlayer;
    let raf = 0;
    const draw = (now: number) => {
      player = advance(player, frames.current, now);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(roads, 0, 0);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const frame = player.curr;
      if (frame) {
        const bar = Math.max(1.2 * t.scale, 3);
        ctx.lineCap = "butt";
        for (const signal of signalBars(geometry, frame.tls_state, t)) {
          ctx.strokeStyle = signalColor(signal.state);
          ctx.lineWidth = bar;
          ctx.beginPath();
          ctx.moveTo(...signal.from);
          ctx.lineTo(...signal.to);
          ctx.stroke();
        }
        const progress = (now - player.startedAt) / player.duration;
        const blink = Math.floor(now / 250) % 2 === 0;
        for (const vehicle of interpolate(player.prev, frame, progress)) drawVehicle(ctx, t, vehicle, blink, colors);
        ctx.fillStyle = colors.text;
        ctx.font = "600 12px ui-monospace, monospace";
        ctx.fillText(`t = ${formatSimTime(frame.sim_time)}  ·  ${frame.vehicles.length} xe`, 10, 18);
        if (frames.current.length > 3) ctx.fillText(`tua nhanh (${frames.current.length} giây đang chờ)`, 10, 34);
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    const poll = setInterval(() => setHasFrames(player.curr !== null), 1000);
    return () => {
      cancelAnimationFrame(raf);
      clearInterval(poll);
    };
  }, [geometry, frames, size, theme, xmin, ymin, xmax, ymax]);

  const ended = status != null && FINAL.includes(status);
  return (
    <div ref={box} className="relative w-full">
      <canvas
        ref={canvas}
        style={{ width: size.width, height: size.height }}
        className="block rounded-lg"
        role="img"
        aria-label="Mô phỏng SUMO: đường, đèn tín hiệu và xe theo từng giây"
      />
      <button
        type="button"
        onClick={() => setWhole((value) => !value)}
        className="absolute right-2 top-2 rounded-md bg-slate-900/70 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-slate-900/90"
      >
        {whole ? "Phóng to nút giao" : "Xem toàn bản đồ"}
      </button>
      {!hasFrames && (
        <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
          <span className="rounded-md bg-slate-900/70 px-3 py-1.5 text-xs text-white">
            {ended ? "Hình mô phỏng chỉ hiện khi lần chạy đang chạy." : "Đang chờ dữ liệu từ SUMO…"}
          </span>
        </div>
      )}
      <div className="mt-2 flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-[11px] text-slate-500 dark:text-slate-400">
        {(["G", "y", "r"] as const).map((s) => (
          <span key={s} className="inline-flex items-center gap-1">
            <span className="h-1.5 w-3 rounded-sm" style={{ background: signalColor(s) }} />
            {s === "G" ? "Đèn xanh" : s === "y" ? "Đèn vàng" : "Đèn đỏ"}
          </span>
        ))}
        {(["car", "motorcycle", "bus", "truck", "emergency"] as const).map((kind) => (
          <span key={kind} className="inline-flex items-center gap-1">
            <span
              className="h-2 w-3 rounded-sm border border-slate-500"
              style={{ background: VEHICLE_STYLE[kind].color }}
            />
            {VEHICLE_STYLE[kind].label}
          </span>
        ))}
      </div>
    </div>
  );
}
