import { render, screen } from "@testing-library/react";
import { beforeEach, vi } from "vitest";
import type { NetGeometry, StepFrame } from "../api/types";
import SumoView from "../components/SumoView";
import { ThemeProvider } from "../theme/ThemeContext";
import {
  FRAME_MS,
  MIN_FRAME_MS,
  advance,
  fitTransform,
  frameDuration,
  idlePlayer,
  interpolate,
  signalBars,
  signalColor,
  toScreen,
} from "../utils/sumoView";

const GEOMETRY: NetGeometry = {
  tls_id: "J1",
  bounds: [0, 0, 100, 50],
  lanes: [
    { id: "E0_0", shape: [[0, 10], [50, 10]], width: 3.2, sidewalk: false },
    { id: "E0_1", shape: [[0, 13.2], [50, 13.2]], width: 3.2, sidewalk: false },
  ],
  junctions: [{ id: "J1", shape: [[50, 5], [60, 5], [60, 20], [50, 20]] }],
  links: [
    { index: 0, lane: "E0_0", movement: "E0--r" },
    { index: 1, lane: "E0_0", movement: "E0--s" },
    { index: 2, lane: "E0_1", movement: "E0--l" },
    { index: 3, lane: ":J1_w0_0", movement: null },
  ],
};

beforeEach(() => {
  // jsdom has no 2D canvas: the view must still render its legend and messages
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
});

const frame = (sim_time: number, x: number, angle = 90): StepFrame => ({
  sim_time,
  tls_state: "GyrG",
  vehicles: [["veh", x, 10, angle, "car", 4.5]],
});

test("fits the network in the canvas with SUMO y pointing up", () => {
  const t = fitTransform([0, 0, 100, 50], 220, 120, 10);

  expect(t.scale).toBe(2);
  expect(toScreen(t, [0, 50])).toEqual([10, 10]); // top-left
  expect(toScreen(t, [100, 0])).toEqual([210, 110]); // bottom-right
});

test("plays one frame per second and speeds up when frames pile up", () => {
  expect(frameDuration(0)).toBe(FRAME_MS);
  expect(frameDuration(3)).toBe(FRAME_MS);
  expect(frameDuration(30)).toBe(FRAME_MS / 10);
  expect(frameDuration(500)).toBe(MIN_FRAME_MS);
});

test("advances to the next frame only after the current one was shown", () => {
  // Arrange
  const queue = [frame(0, 0), frame(1, 10)];

  // Act
  const first = advance(idlePlayer, queue, 100);
  const early = advance(first, queue, 600);
  const next = advance(early, queue, 1100);

  // Assert
  expect(first.curr?.sim_time).toBe(0);
  expect(early).toBe(first);
  expect(next.prev?.sim_time).toBe(0);
  expect(next.curr?.sim_time).toBe(1);
  expect(queue).toHaveLength(0);
});

test("moves vehicles smoothly between two frames", () => {
  const halfway = interpolate(frame(0, 0, 350), frame(1, 10, 10), 0.5);

  expect(halfway[0][1]).toBe(5);
  expect(halfway[0][3]).toBe(360); // turns 20° through north, not 340° the long way
  expect(interpolate(null, frame(1, 10), 0.5)[0][1]).toBe(10);
});

test("does not slide vehicles across frames dropped from a backlog", () => {
  expect(interpolate(frame(0, 0), frame(60, 30), 0.5)[0][1]).toBe(30); // 60 s apart
  expect(interpolate(frame(0, 0), frame(1, 90), 0.5)[0][1]).toBe(90); // 90 m in one second
});

test("draws one signal bar per link across the stop line of its lane", () => {
  const t = fitTransform(GEOMETRY.bounds, 100, 50, 0);

  const bars = signalBars(GEOMETRY, "GyrG", t);

  expect(bars.map((bar) => bar.state)).toEqual(["G", "y", "r"]); // the crossing link has no lane drawn
  expect(bars[0].from[0]).toBeCloseTo(50);
  expect(signalColor("y")).not.toBe(signalColor("G"));
});

test("shows a waiting message until SUMO frames arrive", () => {
  render(
    <ThemeProvider>
      <SumoView geometry={GEOMETRY} frames={{ current: [] }} status="running" />
    </ThemeProvider>,
  );

  expect(screen.getByText("Đang chờ dữ liệu từ SUMO…")).toBeInTheDocument();
  expect(screen.getByText("Đèn vàng")).toBeInTheDocument();
});

test("tells a finished run has no live picture", () => {
  render(
    <ThemeProvider>
      <SumoView geometry={GEOMETRY} frames={{ current: [] }} status="finished" />
    </ThemeProvider>,
  );

  expect(screen.getByText("Hình mô phỏng chỉ hiện khi lần chạy đang chạy.")).toBeInTheDocument();
});
