import { useEffect, useState, type FormEvent } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { Camera, Cpu, Play, ShieldCheck } from "lucide-react";
import { errorMessage } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import Radar from "../components/reactbits/Radar";
import { ErrorText, Field } from "../components/ui";

type SignalState = "red" | "amber" | "green";
type HeroMode = "auto" | SignalState;
type FeatureKey = "camera" | "llm" | "fallback";

const SIGNAL_META: Record<
  SignalState,
  { color: string; label: string; speed: number; radarMode: "sweep" | "pulse"; pillClass: string }
> = {
  green: {
    color: "#10b981",
    label: "Thông thoáng · GO",
    speed: 0.75,
    radarMode: "sweep",
    pillClass: "bg-emerald-400 shadow-[0_0_16px_rgba(52,211,153,0.95)] ring-2 ring-emerald-200/70",
  },
  amber: {
    color: "#f59e0b",
    label: "Cảnh báo · SLOW",
    speed: 0.45,
    radarMode: "sweep",
    pillClass: "bg-amber-400 shadow-[0_0_16px_rgba(251,191,36,0.95)] ring-2 ring-amber-200/70",
  },
  red: {
    color: "#f43f5e",
    label: "Dừng đèn · STOP",
    speed: 0.35,
    radarMode: "pulse",
    pillClass: "bg-rose-500 shadow-[0_0_16px_rgba(244,63,94,0.95)] ring-2 ring-rose-300/70",
  },
};

const FEATURES: Record<
  FeatureKey,
  { label: string; title: string; detail: string; badge: string; color: string }
> = {
  camera: {
    label: "Camera ROI",
    title: "Nhận diện & đếm xe theo từng làn",
    detail: "Phân tích luồng video/RTSP theo vùng ROI vẽ trực tiếp trên ảnh chụp nút giao và truyền số liệu về bộ điều khiển.",
    badge: "YOLO / Mock Plugin",
    color: "text-sky-300 border-sky-400/30 bg-sky-500/15",
  },
  llm: {
    label: "LLM có giải thích",
    title: "Chọn pha thông minh kèm lý do rõ ràng",
    detail: "Agent đọc mật độ từng hướng, xe ưu tiên và sự cố để quyết định pha đèn cùng nhật ký tool call minh bạch.",
    badge: "ReAct + Tools",
    color: "text-violet-300 border-violet-400/30 bg-violet-500/15",
  },
  fallback: {
    label: "Max-Pressure",
    title: "Chuyển chế độ an toàn tức thì",
    detail: "Khi LLM phản hồi lỗi hoặc quá thời gian chờ, hệ thống tự quay về thuật toán Max-Pressure không gián đoạn giao thông.",
    badge: "Fail-safe 24/7",
    color: "text-amber-300 border-amber-400/30 bg-amber-500/15",
  },
};

function TrafficSignalPill({ state }: { state: SignalState }) {
  const hint =
    state === "green" ? "Đèn xanh · sẵn sàng" : state === "amber" ? "Đang nhập…" : "Chờ thông tin";
  return (
    <div
      className="inline-flex items-center gap-2.5 rounded-full border border-[#24324E] bg-[#090E1A] px-3 py-1.5"
      aria-live="polite"
    >
      <div className="flex items-center gap-1.5">
        {(["red", "amber", "green"] as const).map((lamp) => {
          const active = state === lamp;
          const on =
            lamp === "red"
              ? "bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.85)]"
              : lamp === "amber"
              ? "bg-amber-400 shadow-[0_0_8px_rgba(251,191,36,0.85)]"
              : "bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]";
          const off =
            lamp === "red" ? "bg-rose-950/80" : lamp === "amber" ? "bg-amber-950/80" : "bg-emerald-950/80";
          return (
            <motion.span
              key={lamp}
              animate={{ scale: active ? 1.2 : 0.92, opacity: active ? 1 : 0.55 }}
              transition={{ type: "spring", stiffness: 500, damping: 28 }}
              className={`h-2.5 w-2.5 rounded-full ${active ? on : off}`}
            />
          );
        })}
      </div>
      <span className="text-[11px] font-medium text-slate-300">{hint}</span>
    </div>
  );
}

export default function LoginPage() {
  const { user, login } = useAuth();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [heroMode, setHeroMode] = useState<HeroMode>("auto");
  const [autoSignal, setAutoSignal] = useState<SignalState>("green");
  const [activeFeature, setActiveFeature] = useState<FeatureKey>("camera");

  useEffect(() => {
    if (heroMode !== "auto") return;
    const sequence: { state: SignalState; ms: number }[] = [
      { state: "green", ms: 5000 },
      { state: "amber", ms: 2000 },
      { state: "red", ms: 3200 },
    ];
    let idx = 0;
    let timer: number;
    const tick = () => {
      idx = (idx + 1) % sequence.length;
      setAutoSignal(sequence[idx].state);
      timer = window.setTimeout(tick, sequence[idx].ms);
    };
    timer = window.setTimeout(tick, sequence[0].ms);
    return () => window.clearTimeout(timer);
  }, [heroMode]);

  if (user) return <Navigate to={(location.state as { from?: string } | null)?.from ?? "/"} replace />;

  const heroSignal: SignalState = heroMode === "auto" ? autoSignal : heroMode;
  const sig = SIGNAL_META[heroSignal];
  const ready = Boolean(username.trim() && password);
  const formSignal: SignalState = error ? "red" : ready ? "green" : username || password ? "amber" : "red";
  const feature = FEATURES[activeFeature];

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(username, password);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <MotionConfig reducedMotion="user">
      <div className="flex min-h-screen bg-[#090E1A] text-slate-100">
        {/* Left interactive photographic + React Bits WebGL2 Radar hero (2/3 width) */}
        <div className="relative hidden overflow-hidden border-r border-[#24324E] bg-[#090E1A] lg:flex lg:w-2/3 lg:flex-col lg:justify-between">
          {/* Real aerial night intersection photo */}
          <img
            src="/assets/hero-intersection.jpg"
            alt="Nút giao thông đô thị ban đêm nhìn từ trên cao"
            decoding="sync"
            className="pointer-events-none absolute inset-0 h-full w-full object-cover object-center opacity-70"
          />

          {/* React Bits WebGL2 Radar overlay (screen-blended cleanly over the real photo) */}
          <div className="pointer-events-auto absolute inset-0 mix-blend-screen opacity-80">
            <Radar
              color={sig.color}
              backgroundColor="#000000"
              mode={sig.radarMode}
              speed={sig.speed}
              trail={0.85}
              scale={1.05}
              ringCount={4}
              spokeCount={8}
              ticks
              targets={10}
              clutter={0.25}
              glow={1.0}
              brightness={1.5}
              gridOpacity={0.85}
              lineWidth={1.5}
              tilt={0.26}
              mouseInteraction
              intro={false}
              grain={0.03}
              fade={0.25}
            />
          </div>

          {/* Vignette gradients so headline and top bar stay super readable */}
          <div
            className="pointer-events-none absolute inset-0 bg-gradient-to-b from-[#090E1A]/80 via-transparent to-[#090E1A]/95"
            aria-hidden="true"
          />
          <div
            className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#090E1A]/50 via-transparent to-[#090E1A]/75"
            aria-hidden="true"
          />

          {/* Top bar: Brand + clickable traffic signal controller */}
          <div className="relative z-10 flex items-center justify-between gap-4 px-10 py-8">
            <div className="flex items-center gap-3">
              <motion.img
                whileHover={{ scale: 1.08, rotate: -2 }}
                transition={{ type: "spring", stiffness: 400, damping: 20 }}
                src="/assets/brand-mark.jpg"
                alt="SmartLight"
                className="h-11 w-11 rounded-xl border border-white/15 object-cover shadow-lg"
              />
              <div>
                <div className="text-base font-bold tracking-tight text-white">SmartLight Control Center</div>
                <div className="text-xs text-slate-300/90">Trung tâm điều hành đèn giao thông thông minh</div>
              </div>
            </div>

            <div className="flex items-center gap-2 rounded-full border border-white/15 bg-[#090E1A]/75 p-1.5 backdrop-blur-md">
              {(["red", "amber", "green"] as const).map((lamp) => (
                <motion.button
                  key={lamp}
                  type="button"
                  whileHover={{ scale: 1.15 }}
                  whileTap={{ scale: 0.9 }}
                  onClick={() => setHeroMode(lamp)}
                  title={SIGNAL_META[lamp].label}
                  aria-label={SIGNAL_META[lamp].label}
                  className={`h-7 w-7 rounded-full transition-colors ${
                    heroSignal === lamp
                      ? SIGNAL_META[lamp].pillClass
                      : lamp === "red"
                      ? "bg-rose-950/80 hover:bg-rose-800/80"
                      : lamp === "amber"
                      ? "bg-amber-950/80 hover:bg-amber-800/80"
                      : "bg-emerald-950/80 hover:bg-emerald-800/80"
                  }`}
                />
              ))}
              <motion.button
                type="button"
                whileTap={{ scale: 0.94 }}
                onClick={() => setHeroMode("auto")}
                className={`ml-0.5 inline-flex items-center gap-1 rounded-full px-3 py-1 text-[11px] font-medium transition-colors ${
                  heroMode === "auto"
                    ? "bg-sky-500/25 text-sky-200 ring-1 ring-sky-400/50"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                <Play className="h-3 w-3" />
                Auto
              </motion.button>
            </div>
          </div>

          {/* Bottom editorial content + Framer Motion layoutId tabs */}
          <div className="relative z-10 flex items-end justify-between gap-8 px-10 pb-10">
            <div className="max-w-xl space-y-4">
              <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-[#090E1A]/65 px-3 py-1 font-mono text-[11px] text-slate-200 backdrop-blur-md">
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: sig.color }} />
                {sig.label}
              </div>

              <h1 className="text-4xl font-bold leading-[1.12] tracking-tight text-white xl:text-[44px]">
                Điều phối nút giao theo thời gian thực
              </h1>
              <p className="text-[15px] leading-relaxed text-slate-200/90">
                Rê chuột trên radar hoặc bấm đèn <b>Đỏ / Vàng / Xanh</b> ở góc trên để thử hiệu ứng giám sát trực tiếp.
              </p>

              {/* Framer Motion shared-element pill tabs */}
              <div className="inline-flex flex-wrap items-center gap-1 rounded-full border border-white/15 bg-[#090E1A]/75 p-1 backdrop-blur-md">
                {(Object.keys(FEATURES) as FeatureKey[]).map((key) => {
                  const active = activeFeature === key;
                  return (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setActiveFeature(key)}
                      className={`relative rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors ${
                        active ? "text-white" : "text-slate-300 hover:text-white"
                      }`}
                    >
                      {active && (
                        <motion.span
                          layoutId="login-feature-pill"
                          transition={{ type: "spring", stiffness: 420, damping: 32 }}
                          className="absolute inset-0 rounded-full bg-sky-500/30 ring-1 ring-sky-400/60"
                        />
                      )}
                      <span className="relative z-10">{FEATURES[key].label}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Smooth crossfading glass feature card */}
            <div className="hidden w-80 shrink-0 xl:block">
              <AnimatePresence mode="wait">
                <motion.div
                  key={activeFeature}
                  initial={{ opacity: 0, y: 10, scale: 0.98 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: -8, scale: 0.98 }}
                  transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
                  className="rounded-2xl border border-white/15 bg-[#090E1A]/80 p-5 backdrop-blur-md"
                >
                  <span
                    className={`mb-2.5 inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${feature.color}`}
                  >
                    {activeFeature === "camera" && <Camera className="h-3 w-3" />}
                    {activeFeature === "llm" && <Cpu className="h-3 w-3" />}
                    {activeFeature === "fallback" && <ShieldCheck className="h-3 w-3" />}
                    {feature.badge}
                  </span>
                  <div className="text-sm font-semibold text-white">{feature.title}</div>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-300">{feature.detail}</p>
                </motion.div>
              </AnimatePresence>
            </div>
          </div>
        </div>

        {/* Right login panel (full-height 1/3 surface on desktop) */}
        <div className="flex w-full items-center justify-center bg-[#0F1629] px-8 py-12 lg:w-1/3 lg:px-10 xl:px-14">
          <motion.form
            onSubmit={submit}
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}
            className="w-full max-w-md space-y-7"
          >
            <div className="flex items-center gap-3 lg:hidden">
              <img
                src="/assets/brand-mark.jpg"
                alt="SmartLight"
                className="h-10 w-10 rounded-xl border border-white/10 object-cover"
              />
              <div>
                <div className="text-base font-bold text-white">SmartLight Control Center</div>
                <div className="text-xs text-slate-400">Điều hành đèn giao thông thông minh</div>
              </div>
            </div>

            <div className="space-y-3">
              <TrafficSignalPill state={formSignal} />
              <div className="space-y-1.5">
                <h2 className="text-3xl font-bold tracking-tight text-white">Đăng nhập</h2>
                <p className="text-sm text-slate-400">Quản trị · Vận hành · Người xem</p>
              </div>
            </div>

            <div className="space-y-5">
              <Field label="Tên đăng nhập">
                <input
                  className="input h-12 px-4 text-[15px] [color-scheme:dark]"
                  autoFocus
                  autoComplete="username"
                  value={username}
                  onChange={(e) => {
                    setUsername(e.target.value);
                    if (error) setError(null);
                  }}
                  placeholder="admin"
                />
              </Field>
              <Field label="Mật khẩu">
                <input
                  className="input h-12 px-4 text-[15px] [color-scheme:dark]"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                    if (error) setError(null);
                  }}
                  placeholder="Nhập mật khẩu"
                />
              </Field>
            </div>

            <ErrorText error={error} />

            <motion.button
              whileHover={busy || !ready ? undefined : { scale: 1.015 }}
              whileTap={busy || !ready ? undefined : { scale: 0.98 }}
              transition={{ type: "spring", stiffness: 450, damping: 28 }}
              className="btn-primary h-12 w-full text-[15px] font-semibold"
              disabled={busy || !ready}
            >
              {busy ? "Đang vào trung tâm…" : "Đăng nhập"}
            </motion.button>

            <p className="border-t border-[#24324E] pt-5 text-center text-xs text-slate-500">
              Môi trường nội bộ · Bảo mật bằng JWT
            </p>
          </motion.form>
        </div>
      </div>
    </MotionConfig>
  );
}
