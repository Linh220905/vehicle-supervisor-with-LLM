import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { get } from "../api/client";
import type { components } from "../api/schema";
import { Card, Empty, Field } from "../components/ui";
import { formatDate } from "../utils/format";

type AuditLogList = components["schemas"]["AuditLogList"];

export default function AuditLogsPage() {
  const [action, setAction] = useState("");
  const logs = useQuery({
    queryKey: ["audit-logs", action],
    queryFn: () => get<AuditLogList>(`/audit-logs?limit=200${action ? `&action=${encodeURIComponent(action)}` : ""}`),
    refetchInterval: 5000,
  });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold">Nhật ký hệ thống (Audit Logs)</h1>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Theo dõi đăng nhập, thu hồi phiên, thao tác người dùng và sự kiện bảo mật.
          </p>
        </div>
        <div className="w-56">
          <Field label="Lọc theo hành động">
            <select className="input" value={action} onChange={(e) => setAction(e.target.value)}>
              <option value="">Tất cả</option>
              <option value="auth.login">auth.login</option>
              <option value="auth.login_failed">auth.login_failed</option>
              <option value="auth.logout_all">auth.logout_all</option>
              <option value="user.create">user.create</option>
              <option value="user.update">user.update</option>
              <option value="user.disable">user.disable</option>
            </select>
          </Field>
        </div>
      </div>

      <Card title={`Bản ghi (${logs.data?.total ?? 0})`}>
        {logs.data?.items.length ? (
          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr>
                  <th>Thời gian</th>
                  <th>Người dùng</th>
                  <th>Hành động</th>
                  <th>Đối tượng</th>
                  <th>IP</th>
                  <th>Chi tiết</th>
                </tr>
              </thead>
              <tbody>
                {logs.data.items.map((item) => (
                  <tr key={item.id}>
                    <td className="whitespace-nowrap font-mono text-xs">{formatDate(item.created_at)}</td>
                    <td className="font-medium">{item.username || "–"}</td>
                    <td>
                      <span className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-xs text-slate-800 dark:bg-slate-800 dark:text-slate-200">
                        {item.action}
                      </span>
                    </td>
                    <td className="font-mono text-xs">{item.resource_id || item.resource_type || "–"}</td>
                    <td className="font-mono text-xs">{item.ip_address || "–"}</td>
                    <td className="max-w-xs truncate font-mono text-xs text-slate-600 dark:text-slate-400">
                      {Object.keys(item.details ?? {}).length ? JSON.stringify(item.details) : "–"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>Chưa có bản ghi audit nào.</Empty>
        )}
      </Card>
    </div>
  );
}
