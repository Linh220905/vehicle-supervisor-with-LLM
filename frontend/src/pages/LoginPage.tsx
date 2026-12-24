import { useEffect, useState, type FormEvent, type MouseEvent } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { Bus, Camera, Car, Cpu, Play, ShieldCheck, Truck } from "lucide-react";
import { errorMessage } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { ErrorText, Field } from "../components/ui";

type SignalState = "red" | "amber" | "green";
type HeroMode = "auto" | SignalState;
type FeatureKey = "camera" | "llm" | "fallback";

const FEATURES: Record<FeatureKey, { label: string; title: string; detail: string; badge: string; color: string }> = {
  camera: {
    label: "Camera ROI trực tiếp",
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
    label: "Dự phòng Max-Pressure",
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
      title={hint}
      aria-live="polite"
    >
      <div className="flex items-center gap-1.5">
        <span
          className={`h-2.5 w-2.5 rounded-full transition-all duration-200 ${
            state === "red" ? "scale-110 bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.85)]" : "bg-rose-950/80"
          }`}
        />
        <span
          className={`h-2.5 w-2.5 rounded-full transition-all duration-200 ${
            state === "amber" ? "scale-110 bg-amber-400 shadow-[0_0_8px_rgba(251,191,36,0.85)]" : "bg-amber-950/80"
          }`}
        />
        <span
          className={`h-2.5 w-2.5 rounded-full transition-all duration-200 ${
            state === "green" ? "scale-110 bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]" : "bg-emerald-950/80"
          }`}
        />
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
  const [errorTick, setErrorTick] = useState(0);
  const [busy, setBusy] = useState(false);

  // Interactive hero states
  const [heroMode, setHeroMode] = useState<HeroMode>("auto");
  const [autoSignal, setAutoSignal] = useState<SignalState>("green");
  const [activeFeature, setActiveFeature] = useState<FeatureKey>("camera");
  const [parallax, setParallax] = useState({ x: 0, y: 0 });
  const [honkId, setHonkId] = useState<number>(0);

  useEffect(() => {
    if (heroMode !== "auto") return;
    const sequence: { state: SignalState; ms: number }[] = [
      { state: "green", ms: 4200 },
      { state: "amber", ms: 1600 },
      { state: "red", ms: 2600 },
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
  const ready = Boolean(username.trim() && password);
  const formSignal: SignalState = error ? "red" : ready ? "green" : username || password ? "amber" : "red";

  const laneStateClass = heroSignal === "red" ? "traffic-paused" : heroSignal === "amber" ? "traffic-slow" : "";
  const signalGlow =
    heroSignal === "green"
      ? "rgba(16, 185, 129, 0.22)"
      : heroSignal === "amber"
      ? "rgba(245, 158, 11, 0.22)"
      : "rgba(244, 63, 94, 0.24)";

  const onHeroMove = (event: MouseEvent<HTMLDivElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const nx = ((event.clientX - rect.left) / rect.width - 0.5) * 2;
    const ny = ((event.clientY - rect.top) / rect.height - 0.5) * 2;
    setParallax({ x: nx * -14, y: ny * -10 });
  };

  const resetParallax = () => setParallax({ x: 0, y: 0 });
  const triggerHonk = () => setHonkId((n) => n + 1);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(username, password);
    } catch (e) {
      setError(errorMessage(e));
      setErrorTick((n) => n + 1);
    } finally {
      setBusy(false);
    }
  };

  const feature = FEATURES[activeFeature];

  return (
    <div className="flex min-h-screen bg-[#090E1A] text-slate-100">
      {/* Left interactive photographic hero panel (2/3 width on desktop) */}
      <div
        className="relative hidden overflow-hidden border-r border-[#24324E] bg-[#0B1120] lg:flex lg:w-2/3 lg:flex-col lg:justify-between"
        onMouseMove={onHeroMove}
        onMouseLeave={resetParallax}
      >
        {/* Parallax aerial night intersection photo */}
        <img
          src="/assets/hero-intersection.jpg"
          alt="Nút giao thông đô thị ban đêm nhìn từ trên cao"
          decoding="sync"
          className="pointer-events-none absolute -inset-6 h-[calc(100%+48px)] w-[calc(100%+48px)] max-w-none object-cover object-center transition-transform duration-300 ease-out"
          style={{ transform: `translate3d(${parallax.x}px, ${parallax.y}px, 0) scale(1.03)` }}
        />

        {/* Dynamic traffic-signal color tint wash reacting to clicks */}
        <div
          className="pointer-events-none absolute inset-0 transition-colors duration-500"
          style={{ background: `radial-gradient(circle at 50% 45%, ${signalGlow}, transparent 68%)` }}
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute inset-0 bg-gradient-to-b from-[#090E1A]/80 via-[#090E1A]/20 to-[#090E1A]/95"
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#090E1A]/55 via-transparent to-[#090E1A]/70"
          aria-hidden="true"
        />

        {/* Top bar: Brand + clickable live traffic light controller */}
        <div className="relative z-10 flex items-center justify-between gap-4 px-10 py-7">
          <div className="flex items-center gap-3">
            <img
              src="/assets/brand-mark.jpg"
              alt="SmartLight"
              className="h-11 w-11 rounded-xl border border-white/15 object-cover shadow-lg transition-transform duration-200 hover:scale-105"
            />
            <div>
              <div className="text-base font-bold tracking-tight text-white">SmartLight Control Center</div>
              <div className="text-xs text-slate-300/90">Trung tâm điều hành đèn giao thông thông minh</div>
            </div>
          </div>

          {/* Interactive traffic signal switch */}
          <div className="flex items-center gap-1.5 rounded-full border border-white/15 bg-[#090E1A]/75 p-1.5 backdrop-blur-md">
            <button
              type="button"
              onClick={() => setHeroMode("red")}
              title="Bật đèn đỏ (dừng xe)"
              className={`h-7 w-7 rounded-full transition-all duration-150 hover:scale-110 active:scale-95 ${
                heroSignal === "red"
                  ? "bg-rose-500 shadow-[0_0_14px_rgba(244,63,94,0.9)] ring-2 ring-rose-300/70"
                  : "bg-rose-950/80 hover:bg-rose-800/80"
              }`}
              aria-label="Đèn đỏ"
            />
            <button
              type="button"
              onClick={() => setHeroMode("amber")}
              title="Bật đèn vàng (chậm lại)"
              className={`h-7 w-7 rounded-full transition-all duration-150 hover:scale-110 active:scale-95 ${
                heroSignal === "amber"
                  ? "bg-amber-400 shadow-[0_0_14px_rgba(251,191,36,0.9)] ring-2 ring-amber-200/70"
                  : "bg-amber-950/80 hover:bg-amber-800/80"
              }`}
              aria-label="Đèn vàng"
            />
            <button
              type="button"
              onClick={() => setHeroMode("green")}
              title="Bật đèn xanh (xe chạy)"
              className={`h-7 w-7 rounded-full transition-all duration-150 hover:scale-110 active:scale-95 ${
                heroSignal === "green"
                  ? "bg-emerald-400 shadow-[0_0_14px_rgba(52,211,153,0.9)] ring-2 ring-emerald-200/70"
                  : "bg-emerald-950/80 hover:bg-emerald-800/80"
              }`}
              aria-label="Đèn xanh"
            />
            <button
              type="button"
              onClick={() => setHeroMode("auto")}
              className={`ml-1 inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-medium transition-colors ${
                heroMode === "auto"
                  ? "bg-sky-500/25 text-sky-200 ring-1 ring-sky-400/50"
                  : "text-slate-300 hover:bg-white/10 hover:text-white"
              }`}
            >
              <Play className="h-3 w-3" />
              Auto
            </button>
          </div>
        </div>

        {/* Center interactive floating feature card reacting to parallax + tabs */}
        <div
          className="relative z-10 my-auto max-w-md px-10 transition-transform duration-300 ease-out"
          style={{ transform: `translate3d(${parallax.x * -0.45}px, ${parallax.y * -0.35}px, 0)` }}
        >
          <div
            key={activeFeature}
            className="anim-enter rounded-2xl border border-white/15 bg-[#090E1A]/75 p-5 backdrop-blur-md"
          >
            <div className="mb-2 flex items-center justify-between gap-2">
              <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${feature.color}`}>
                {activeFeature === "camera" && <Camera className="h-3 w-3" />}
                {activeFeature === "llm" && <Cpu className="h-3 w-3" />}
                {activeFeature === "fallback" && <ShieldCheck className="h-3 w-3" />}
                {feature.badge}
              </span>
              <span className="font-mono text-[10px] text-slate-400">
                {heroSignal === "green" ? "GO · 100%" : heroSignal === "amber" ? "SLOW · 40%" : "STOP · 0%"}
              </span>
            </div>
            <div className="text-sm font-semibold text-white">{feature.title}</div>
            <p className="mt-1 text-xs leading-relaxed text-slate-300">{feature.detail}</p>
          </div>
        </div>

        {/* Bottom headline + clickable feature tabs + interactive vehicle lane */}
        <div className="relative z-10 space-y-4">
          <div className="max-w-2xl space-y-3 px-10">
            <h1 className="text-4xl font-bold leading-[1.12] tracking-tight text-white xl:text-[44px]">
              Điều phối nút giao theo thời gian thực
            </h1>
            <p className="max-w-xl text-[15px] leading-relaxed text-slate-200/90">
              Thử bấm đèn <b>Đỏ / Vàng / Xanh</b> ở góc trên hoặc chọn từng tính năng bên dưới để tương tác trực tiếp.
            </p>
            <div className="flex flex-wrap items-center gap-2 pt-1">
              {(Object.keys(FEATURES) as FeatureKey[]).map((key) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setActiveFeature(key)}
                  onMouseEnter={() => setActiveFeature(key)}
                  className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition-all duration-150 hover:-translate-y-0.5 active:scale-95 ${
                    activeFeature === key
                      ? "border-sky-400/60 bg-sky-500/25 text-white shadow-[0_0_12px_rgba(14,165,233,0.3)]"
                      : "border-white/15 bg-[#090E1A]/60 text-slate-300 hover:border-white/30 hover:text-white"
                  }`}
                >
                  {FEATURES[key].label}
                </button>
              ))}
            </div>
          </div>

          {/* Interactive animated mini highway track (click any vehicle to honk!) */}
          <div
            className="relative h-12 overflow-hidden border-t border-white/15 bg-[#090E1A]/85 backdrop-blur-sm"
            title="Bấm vào xe để bóp còi!"
          >
            <div
              className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 opacity-30"
              style={{
                backgroundImage: "repeating-linear-gradient(to right, #94a3b8 0 18px, transparent 18px 38px)",
              }}
            />

            <button
              type="button"
              onClick={triggerHonk}
              aria-label="Xe ô tô"
              className={`anim-hero-car-1 ${laneStateClass} absolute top-1.5 flex items-center gap-1 rounded-full px-1 text-sky-300 transition-transform hover:scale-125`}
            >
              <span className="h-1 w-6 rounded-full bg-gradient-to-r from-transparent to-rose-400/80" />
              <Car className="h-4 w-4" />
              <span className="h-1 w-7 rounded-full bg-gradient-to-r from-sky-100 to-transparent" />
            </button>

            <button
              type="button"
              onClick={triggerHonk}
              aria-label="Xe buýt"
              className={`anim-hero-car-2 ${laneStateClass} absolute top-1.5 flex items-center gap-1 rounded-full px-1 text-emerald-300 transition-transform hover:scale-125`}
            >
              <span className="h-1 w-5 rounded-full bg-gradient-to-r from-transparent to-rose-400/80" />
              <Bus className="h-4 w-4" />
              <span className="h-1 w-6 rounded-full bg-gradient-to-r from-emerald-100 to-transparent" />
            </button>

            <button
              type="button"
              onClick={triggerHonk}
              aria-label="Xe tải"
              className={`anim-hero-car-3 ${laneStateClass} absolute bottom-1.5 flex items-center gap-1 rounded-full px-1 text-amber-300 transition-transform hover:scale-125`}
            >
              <span className="h-1 w-6 rounded-full bg-gradient-to-l from-amber-100 to-transparent" />
              <Truck className="h-4 w-4 -scale-x-100" />
              <span className="h-1 w-5 rounded-full bg-gradient-to-l from-transparent to-rose-400/80" />
            </button>

            {honkId > 0 && (
              <div
                key={honkId}
                className="pointer-events-none absolute right-6 top-1/2 -translate-y-1/2 flex items-center gap-1.5 rounded-full border border-sky-400/40 bg-sky-500/20 px-2.5 py-0.5 text-[11px] font-medium text-sky-200"
              >
                <span className="anim-beep-ring h-2 w-2 rounded-full bg-sky-300" />
                Bíp bíp!
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Right login panel (full-height 1/3 surface on desktop) */}
      <div className="relative flex w-full items-center justify-center overflow-hidden bg-[#0F1629] px-8 py-12 lg:w-1/3 lg:px-10 xl:px-14">
        <form
          key={errorTick}
          onSubmit={submit}
          className={`w-full max-w-md space-y-7 ${error ? "anim-brake-shake" : "anim-enter"}`}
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

          <button
            className="btn-primary relative h-12 w-full overflow-hidden text-[15px] font-semibold transition-transform active:scale-[0.98]"
            disabled={busy || !ready}
          >
            {busy ? (
              <>
                <Car className="anim-button-zoom pointer-events-none absolute left-0 h-4 w-4 text-sky-100/90" />
                <span>Đang vào trung tâm…</span>
              </>
            ) : (
              <span>Đăng nhập</span>
            )}
          </button>

          <p className="border-t border-[#24324E] pt-5 text-center text-xs text-slate-500">
            Môi trường nội bộ · Bảo mật bằng JWT
          </p>
        </form>
      </div>
    </div>
  );
}
