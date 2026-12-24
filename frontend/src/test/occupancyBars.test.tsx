import { render, screen } from "@testing-library/react";
import type { IntersectionState, RunStatic } from "../api/types";
import OccupancyBars from "../components/OccupancyBars";

const STATIC = {
  scenario: "4way",
  controller: "llm",
  observation_source: "camera",
  phase_count: 2,
  phase_movements: { "0": ["E0--s"], "1": ["-E1--s"] },
  movements: ["E0--s", "-E1--s"],
  layout: {},
} as unknown as RunStatic;

const state = (source: "camera" | "detector", status: "ok" | "offline"): IntersectionState =>
  ({
    sim_time: 10,
    current_phase_id: 0,
    occupancy: { "E0--s": source === "camera" ? 30 : 12, "-E1--s": source === "camera" ? null : 8 },
    occupancy_source: source,
    detector_state: {},
    emergency_vehicles: [],
    accidents: [],
    blocked_movements: [],
    camera: { status, movements: status === "ok" ? { "E0--s": { vehicle_count: 5, occupancy_est: 30 } } : {} },
  }) as unknown as IntersectionState;

// the per-movement tags are identified by their tooltip (the footnote below the bars repeats the words)
const CAM = "Ước lượng từ camera";
const NONE = "Camera không đọc được hướng này";
const SUMO = "Cảm biến SUMO";

describe("OccupancyBars source tags", () => {
  it("camera-only run: a movement the camera cannot see is 'không có', never 'SUMO'", () => {
    render(<OccupancyBars staticInfo={STATIC} state={state("camera", "ok")} phaseId={0} />);
    expect(screen.getAllByTitle(CAM)).toHaveLength(1);
    expect(screen.getAllByTitle(NONE)).toHaveLength(1);
    expect(screen.queryByTitle(SUMO)).toBeNull();
  });

  it("camera-only run with the camera offline tags every movement 'không có'", () => {
    render(<OccupancyBars staticInfo={STATIC} state={state("camera", "offline")} phaseId={0} />);
    expect(screen.getAllByTitle(NONE)).toHaveLength(2);
    expect(screen.queryByTitle(SUMO)).toBeNull();
  });

  it("fused/detector run keeps the SUMO tag for movements read from the loop detectors", () => {
    render(<OccupancyBars staticInfo={STATIC} state={state("detector", "ok")} phaseId={0} />);
    expect(screen.getAllByTitle(SUMO)).toHaveLength(1);
    expect(screen.queryByTitle(NONE)).toBeNull();
  });
});
