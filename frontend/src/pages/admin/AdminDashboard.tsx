import React, { useEffect, useState } from "react";
import { BarChart3, CheckCircle2, Clock, ShieldAlert, Users } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { AnalyticsSummary } from "../../types";
import { formatStatusLabel } from "../../utils/date";

export const AdminDashboard: React.FC = () => {
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);

  useEffect(() => {
    api.get<AnalyticsSummary>("/api/admin/analytics").then((res) => setAnalytics(res.data));
  }, []);

  if (!analytics) {
    return (
      <DashboardLayout>
        <div className="text-sm text-slate-500">Loading live university analytics...</div>
      </DashboardLayout>
    );
  }

  const cards = [
    { label: "Total Submitted Requests", value: analytics.total_submitted_requests, icon: <BarChart3 className="w-4 h-4 text-sky-600" /> },
    { label: "Awaiting Assignment", value: analytics.requests_awaiting_assignment, icon: <Clock className="w-4 h-4 text-amber-600" /> },
    { label: "Accepted Support Requests", value: analytics.accepted_referrals, icon: <Users className="w-4 h-4 text-indigo-600" /> },
    { label: "Confirmed Appointments", value: analytics.confirmed_appointments, icon: <CheckCircle2 className="w-4 h-4 text-teal-600" /> },
    { label: "Completed Support Connections", value: analytics.completed_support_connections, icon: <CheckCircle2 className="w-4 h-4 text-emerald-600" /> },
    { label: "Pending Follow-Ups", value: analytics.pending_follow_ups, icon: <Clock className="w-4 h-4 text-purple-600" /> },
    {
      label: "Avg Provider Response (hrs)",
      value: analytics.average_provider_response_hours !== null ? `${analytics.average_provider_response_hours}h` : "—",
      icon: <Clock className="w-4 h-4 text-sky-600" />,
    },
    { label: "Urgent Safety Escalations", value: analytics.urgent_safety_cases, icon: <ShieldAlert className="w-4 h-4 text-rose-600" /> },
  ];

  const distEntries = Object.entries(analytics.referral_status_distribution);
  const maxVal = Math.max(1, ...distEntries.map(([, v]) => v));

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">University Wellbeing Analytics</h1>
          <p className="text-sm text-slate-600">
            Live database metrics across triage requests, provider responsiveness, and completed human connections.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {cards.map((c) => (
            <div key={c.label} className="bg-white rounded-2xl border border-slate-200 p-5">
              <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
                {c.icon}
                <span>{c.label}</span>
              </div>
              <div className="text-3xl font-bold text-slate-900 mt-2">{c.value}</div>
            </div>
          ))}
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6">
          <h2 className="font-semibold text-slate-900 mb-4">Request Status Distribution</h2>
          {distEntries.length === 0 ? (
            <p className="text-sm text-slate-500">No support requests recorded in the database yet.</p>
          ) : (
            <div className="space-y-3">
              {distEntries.map(([status, count]) => (
                <div key={status}>
                  <div className="flex justify-between text-xs font-medium text-slate-700 mb-1">
                    <span>{formatStatusLabel(status)}</span>
                    <span>{count}</span>
                  </div>
                  <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-sky-600 to-teal-500 rounded-full"
                      style={{ width: `${Math.round((count / maxVal) * 100)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
};
