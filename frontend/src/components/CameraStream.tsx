import { useState } from "react";
import { authUrl } from "../api/client";

/**
 * Renders either:
 * - Static pre-rendered YOLO MP4 (`CAMERA_STREAM_MODE=static`, VPS mode — zero live inference), or
 * - Live MJPEG stream from the YOLO pipeline (`CAMERA_STREAM_MODE=live`).
 */
export default function CameraStream({
  cameraId,
  annotated = true,
  staticMode = false,
}: {
  cameraId: string;
  annotated?: boolean;
  staticMode?: boolean;
}) {
  const [failed, setFailed] = useState(false);
  const [key, setKey] = useState(0);
  // The mode is only known once /api/health answers; a live attempt that failed before that must not
  // hide the pre-rendered video (a viewer cannot start the live pipeline, so its first try always fails).
  const [prevStatic, setPrevStatic] = useState(staticMode);
  if (staticMode !== prevStatic) {
    setPrevStatic(staticMode);
    setFailed(false);
  }

  if (failed) {
    return (
      <div className="flex aspect-video w-full flex-col items-center justify-center gap-2 rounded-lg bg-slate-100 text-sm text-slate-600 dark:bg-slate-900 dark:text-slate-400">
        Không nhận được hình từ camera.
        <button className="btn-secondary" onClick={() => { setFailed(false); setKey((k) => k + 1); }}>
          Thử lại
        </button>
      </div>
    );
  }
  if (staticMode) {
    return (
      <video
        key={`${cameraId}-${key}`}
        className="aspect-video w-full rounded-lg bg-black object-cover"
        src={authUrl(`/cameras/${cameraId}/video`, { v: String(key) })}
        autoPlay
        loop
        muted
        playsInline
        controls
        onError={() => setFailed(true)}
      />
    );
  }
  return (
    <img key={key} alt="Camera" className="w-full rounded-lg bg-slate-200"
      src={authUrl(`/cameras/${cameraId}/stream`, { annotated: String(annotated), v: String(key) })}
      onError={() => setFailed(true)} />
  );
}
