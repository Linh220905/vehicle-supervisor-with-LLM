import { useState, type FormEvent } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { errorMessage } from "../api/client";
import { useAuth } from "../auth/AuthContext";
import { ErrorText, Field } from "../components/ui";

export default function LoginPage() {
  const { user, login } = useAuth();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={(location.state as { from?: string } | null)?.from ?? "/"} replace />;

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
    <div className="flex min-h-screen bg-[#090E1A] text-slate-100">
      {/* Left full-bleed photographic hero panel (2/3 width on desktop) */}
      <div className="relative hidden overflow-hidden border-r border-[#24324E] lg:flex lg:w-2/3 lg:flex-col lg:justify-between">
        <img
          src="/assets/hero-intersection.jpg"
          alt="Nút giao thông đô thị ban đêm nhìn từ trên cao"
          className="absolute inset-0 h-full w-full object-cover object-center"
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
        <div className="relative z-10 flex items-center gap-3 px-10 py-8">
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
          <div className="space-y-2.5">
            <h1 className="text-4xl font-bold leading-[1.12] tracking-tight text-white xl:text-[44px]">
              Điều phối nút giao theo thời gian thực
            </h1>
            <p className="max-w-xl text-[15px] leading-relaxed text-slate-200/90">
              Kết hợp đếm xe từ camera theo vùng ROI, chọn pha thích ứng bằng LLM kèm giải thích rõ ràng
              và cơ chế tự chuyển về Max-Pressure khi có sự cố.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-white/15 pt-4 text-xs font-medium text-slate-300">
            <span>Camera ROI trực tiếp</span>
            <span>LLM có giải thích</span>
            <span>Dự phòng Max-Pressure</span>
            <span className="ml-auto text-slate-400">Mock &amp; SUMO</span>
          </div>
        </div>
      </div>

      {/* Right login panel (1/3 width on desktop) */}
      <div className="flex w-full items-center justify-center p-6 lg:w-1/3 lg:px-7 xl:px-9">
        <form
          onSubmit={submit}
          className="w-full space-y-6 rounded-2xl border border-[#24324E] bg-[#0F1629] p-8 xl:p-10"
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

          <div className="space-y-1.5">
            <h2 className="text-2xl font-bold tracking-tight text-white">Đăng nhập</h2>
            <p className="text-sm text-slate-400">Quản trị · Vận hành · Người xem</p>
          </div>

          <div className="space-y-4">
            <Field label="Tên đăng nhập">
              <input
                className="input h-11 px-3.5 text-[15px]"
                autoFocus
                autoComplete="username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
              />
            </Field>
            <Field label="Mật khẩu">
              <input
                className="input h-11 px-3.5 text-[15px]"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Nhập mật khẩu"
              />
            </Field>
          </div>

          <ErrorText error={error} />

          <button
            className="btn-primary h-11 w-full text-[15px] font-semibold"
            disabled={busy || !username || !password}
          >
            {busy ? "Đang đăng nhập…" : "Đăng nhập"}
          </button>

          <p className="border-t border-[#24324E] pt-4 text-center text-xs text-slate-500">
            Môi trường nội bộ · Bảo mật bằng JWT
          </p>
        </form>
      </div>
    </div>
  );
}
