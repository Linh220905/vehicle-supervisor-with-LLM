import { useEffect, useReducer, useRef, useState, type MutableRefObject } from "react";
import { wsUrl } from "../api/client";
import type { StepFrame, WsMessage } from "../api/types";
import { initialLiveState, runSocketReducer, type RunLiveState } from "./runSocketReducer";

const FINAL = new Set(["finished", "stopped", "failed"]);
/** Frames waiting to be drawn; older ones are dropped when the view falls this far behind. */
export const MAX_QUEUED_FRAMES = 120;

export interface LiveRun extends RunLiveState {
  connected: boolean;
  /** step.frame messages not drawn yet (oldest first). Kept out of React state: they arrive every SUMO second. */
  frames: MutableRefObject<StepFrame[]>;
}

/** Live view of one run over /ws/runs/{id}; reconnects with backoff while the run is not final. */
export function useRunSocket(runId: string | null): LiveRun {
  const [state, dispatch] = useReducer(runSocketReducer, initialLiveState);
  const [connected, setConnected] = useState(false);
  const frames = useRef<StepFrame[]>([]);

  useEffect(() => {
    dispatch({ type: "reset" });
    frames.current = [];
    if (!runId) return;
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let pinger: ReturnType<typeof setInterval> | undefined;
    let attempt = 0;
    let closedByUs = false;
    let final = false;

    const connect = () => {
      socket = new WebSocket(wsUrl(`/ws/runs/${runId}`));
      socket.onopen = () => {
        attempt = 0;
        setConnected(true);
        pinger = setInterval(() => socket?.readyState === WebSocket.OPEN && socket.send('{"type":"ping"}'), 25000);
      };
      socket.onmessage = (event) => {
        const msg = JSON.parse(event.data) as WsMessage;
        if (msg.type === "step.frame") {
          const queue = frames.current;
          queue.push(msg.data);
          if (queue.length > MAX_QUEUED_FRAMES) queue.splice(0, queue.length - MAX_QUEUED_FRAMES);
          return;
        }
        if (msg.type === "run.status" && FINAL.has(msg.data.status)) final = true;
        dispatch(msg);
      };
      socket.onclose = (event) => {
        setConnected(false);
        clearInterval(pinger);
        if (closedByUs || final || event.code === 4401 || event.code === 4404) return;
        attempt += 1;
        timer = setTimeout(connect, Math.min(10000, 500 * 2 ** attempt));
      };
    };
    connect();
    return () => {
      closedByUs = true;
      clearTimeout(timer);
      clearInterval(pinger);
      socket?.close();
    };
  }, [runId]);

  return { ...state, connected, frames };
}
