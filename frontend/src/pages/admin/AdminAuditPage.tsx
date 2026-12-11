import React, { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { formatLocalDateTime } from "../../utils/date";
import { useToast } from "../../contexts/ToastContext";

export const AdminAuditPage: React.FC = () => {
  const { showToast } = useToast();
  const [logs, setLogs] = useState<any[]>([]);
  const [uniName, setUniName] = useState("");
  const [emergencyInfo, setEmergencyInfo] = useState("");
  const [retentionDays, setRetentionDays] = useState(365);

  useEffect(() => {
    Promise.all([api.get("/api/admin/audit-logs"), api.get("/api/admin/university")]).then(
      ([lRes, uRes]) => {
        setLogs(lRes.data);
        setUniName(uRes.data.name);
        setEmergencyInfo(uRes.data.emergency_contact_info);
        setRetentionDays(uRes.data.data_retention_days);
      }
    );
  }, []);

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.patch("/api/admin/university", {
      name: uniName,
      emergency_contact_info: emergencyInfo,
      data_retention_days: retentionDays,
    });
    showToast("University configuration saved", "success");
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">University Configuration & Audit Logs</h1>
          <p className="text-sm text-slate-600">
            Manage institutional emergency contacts, retention policy, and security audit trail.
          </p>
        </div>

        <form onSubmit={handleSaveConfig} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <h2 className="font-semibold text-slate-900 text-sm">Institutional Settings</h2>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">University Name</label>
              <input
                type="text"
                value={uniName}
                onChange={(e) => setUniName(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">
                Data Retention (Days)
              </label>
              <input
                type="number"
                min={30}
                max={3650}
                value={retentionDays}
                onChange={(e) => setRetentionDays(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Campus Emergency Contact Info
            </label>
            <input
              type="text"
              value={emergencyInfo}
              onChange={(e) => setEmergencyInfo(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <button type="submit" className="px-4 py-2 rounded-xl bg-sky-600 text-white text-xs font-semibold">
            Save Configuration
          </button>
        </form>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
          <h2 className="font-semibold text-slate-900 flex items-center gap-2 text-sm">
            <Shield className="w-4 h-4 text-teal-600" />
            <span>Recent Security & Administrative Audit Logs</span>
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="py-2 pr-4">Timestamp</th>
                  <th className="py-2 pr-4">Action</th>
                  <th className="py-2 pr-4">Actor Role</th>
                  <th className="py-2 pr-4">Resource</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="py-2 pr-4 text-slate-500">{formatLocalDateTime(l.created_at)}</td>
                    <td className="py-2 pr-4 font-semibold text-slate-800">{l.action}</td>
                    <td className="py-2 pr-4 text-slate-600">{l.actor_role || "SYSTEM"}</td>
                    <td className="py-2 pr-4 text-slate-600">
                      {l.resource_type} #{l.resource_id}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
