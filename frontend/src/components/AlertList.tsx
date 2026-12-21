import { AlertTriangle, Info, XCircle } from "lucide-react";
import type { Alert } from "../api/types";
import { Empty } from "./ui";

const TITLE: Record<Alert["code"], string> = {
  EMERGENCY_APPROACHING: "Xe ưu tiên đang tới",
  ACCIDENT: "Tai nạn chặn làn",
  SENSOR_FAILURE: "Cảm biến hỏng",
  CAMERA_OFFLINE: "Mất tín hiệu camera",
  LLM_FALLBACK: "LLM lỗi, chuyển Max-Pressure",
  OVERRIDE: "Can thiệp thủ công",
};

const LEVEL: Record<Alert["level"], string> = {
  info: "border-sky-200 bg-sky-50 text-sky-900 dark:border-sky-500/30 dark:bg-sky-500/10 dark:text-sky-200",
  warning: "border-amber-200 bg-amber-50 text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200",
  error: "border-rose-200 bg-rose-50 text-rose-900 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200",
};

const LEVEL_ICON = {
  info: <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-sky-500" />,
  warning: <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />,
  error: <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-500" />,
};

export default function AlertList({ alerts }: { alerts: (Alert & { ts: string })[] }) {
  if (alerts.length === 0) return <Empty>Không có cảnh báo.</Empty>;
  return (
    <ul className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
      {alerts.map((alert, i) => (
        <li key={`${alert.ts}-${i}`} className={`flex items-start gap-2 rounded-lg border px-2.5 py-2 text-xs ${LEVEL[alert.level]}`}>
          {LEVEL_ICON[alert.level]}
          <span className="min-w-0 flex-1">
            <b className="block font-semibold">{TITLE[alert.code] ?? alert.code}</b>
            <span className="mt-0.5 block opacity-90">{alert.message}</span>
          </span>
          <span className="shrink-0 whitespace-nowrap font-mono text-[10px] opacity-70">
            {new Date(alert.ts).toLocaleTimeString("vi-VN")}
          </span>
        </li>
      ))}
    </ul>
  );
}
