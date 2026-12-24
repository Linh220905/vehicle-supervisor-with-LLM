import { useState, type FormEvent } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { Car } from "lucide-react";
import { errorMessage } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { ErrorText, Field } from "../components/ui";

type SignalState = "red" | "amber" | "green";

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
            state === "red"
              ? "scale-110 bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.75)]"
              : "bg-rose-950/80"
          }`}
        />
        <span
          className={`h-2.5 w-2.5 rounded-full transition-all duration-200 ${
            state === "amber"
              ? "scale-110 bg-amber-400 shadow-[0_0_8px_rgba(251,191,36,0.75)]"
              : "bg-amber-950/80"
          }`}
        />
        <span
          className={`h-2.5 w-2.5 rounded-full transition-all duration-200 ${
            state === "green"
              ? "scale-110 bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]"
              : "bg-emerald-950/80"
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

  if (user) return <Navigate to={(location.state as { from?: string } | null)?.from ?? "/"} replace />;

  const ready = Boolean(username.trim() && password);
  const signalState: SignalState = error ? "red" : ready ? "green" : username || password ? "amber" : "red";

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

  return (
    <div className="flex min-h-screen bg-[#090E1A] text-slate-100">
      {/* Left full-bleed photographic hero panel (2/3 width on desktop) */}
      <div className="relative hidden overflow-hidden border-r border-[#24324E] lg:flex lg:w-2/3 lg:flex-col lg:justify-between">
        <img
          src="/assets/hero-intersection.jpg"
          alt="Nút giao thông đô thị ban đêm nhìn từ trên cao"
          className="anim-kenburns absolute inset-0 h-full w-full object-cover object-center"
        />
        {/* Clean editorial gradients for crisp text contrast */}
        <div
          className="absolute inset-0 bg-gradient-to-b from-[#090E1A]/80 via-[#090E1A]/20 to-[#090E1A]/95"
          aria-hidden="true"
        />
        <div
          className="absolute inset-0 bg-gradient-to-r from-[#090E1A]/60 via-transparent to-[#090E1A]/75"
          aria-hidden="true"
        />

        {/* Top brand bar */}
        <div className="anim-enter relative z-10 flex items-center gap-3 px-10 py-8">
          <img
            src="/assets/brand-mark.jpg"
            alt="SmartLight"
            className="h-11 w-11 rounded-xl border border-white/15 object-cover shadow-lg"
          />
          <div>
            <div className="text-base font-bold tracking-tight text-white">SmartLight Control Center</div>
            <div className="text-xs text-slate-300/90">Trung tâm điều hành đèn giao thông thông minh</div>
          </div>
        </div>

        {/* Bottom editorial headline & clean summary */}
        <div className="relative z-10 max-w-2xl space-y-5 px-10 pb-10">
          <div className="anim-enter space-y-2.5" style={{ animationDelay: "60ms" }}>
            <h1 className="text-4xl font-bold leading-[1.12] tracking-tight text-white xl:text-[44px]">
              Điều phối nút giao theo thời gian thực
            </h1>
            <p className="max-w-xl text-[15px] leading-relaxed text-slate-200/90">
              Kết hợp đếm xe từ camera theo vùng ROI, chọn pha thích ứng bằng LLM kèm giải thích rõ ràng
              và cơ chế tự chuyển về Max-Pressure khi có sự cố.
            </p>
          </div>

          <div
            className="anim-enter flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-white/15 pt-4 text-xs font-medium text-slate-300"
            style={{ animationDelay: "120ms" }}
          >
            <span>Camera ROI trực tiếp</span>
            <span>LLM có giải thích</span>
            <span>Dự phòng Max-Pressure</span>
            <span className="ml-auto text-slate-400">Mock &amp; SUMO</span>
          </div>
        </div>

        {/* Playful subtle traffic light-stream streaks gliding along bottom edge */}
        <div className="pointer-events-none absolute inset-x-0 bottom-0 z-10 h-1 overflow-hidden bg-white/5" aria-hidden="true">
          <div className="anim-lane-right absolute top-0 h-0.5 w-24 rounded-full bg-gradient-to-r from-transparent via-sky-300 to-white" />
          <div className="anim-lane-left absolute bottom-0 h-0.5 w-20 rounded-full bg-gradient-to-l from-transparent via-rose-400 to-amber-300" />
        </div>
      </div>

      {/* Right login panel (full-height 1/3 surface on desktop) */}
      <div className="relative flex w-full items-center justify-center overflow-hidden bg-[#0F1629] px-8 py-12 lg:w-1/3 lg:px-10 xl:px-14">
        <form
          key={errorTick}
          onSubmit={submit}
          className={`w-full max-w-md space-y-7 ${error ? "anim-brake-shake" : "anim-enter"}`}
          style={!error ? { animationDelay: "90ms" } : undefined}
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
            <TrafficSignalPill state={signalState} />
            <div className="space-y-1.5">
              <h2 className="text-3xl font-bold tracking-tight text-white">Đăng nhập</h2>
              <p className="text-sm text-slate-400">Quản trị · Vận hành · Người xem</p>
            </div>
          </div>

          <div className="space-y-5">
            <Field label="Tên đăng nhập">
              <input
                className="input h-12 px-4 text-[15px]"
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
                className="input h-12 px-4 text-[15px]"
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
            className="btn-primary relative h-12 w-full overflow-hidden text-[15px] font-semibold active:scale-[0.985]"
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

        {/* Playful ambient miniature road lane at the bottom of the login panel */}
        <div
          className="pointer-events-none absolute inset-x-0 bottom-0 h-7 overflow-hidden border-t border-[#24324E]/80 bg-[#090E1A]/70"
          aria-hidden="true"
        >
          <div
            className="absolute inset-x-0 top-1/2 h-px -translate-y-1/2 opacity-30"
            style={{
              backgroundImage: "repeating-linear-gradient(to right, #94a3b8 0 12px, transparent 12px 26px)",
            }}
          />
          <div className="anim-car-drive absolute top-1/2 -mt-2 flex items-center gap-1 text-sky-400/80">
            <span className="h-1 w-4 rounded-full bg-gradient-to-r from-transparent to-rose-400/70" />
            <Car className="h-4 w-4" />
            <span className="h-1 w-5 rounded-full bg-gradient-to-r from-sky-200/80 to-transparent" />
          </div>
        </div>
      </div>
    </div>
  );
}
