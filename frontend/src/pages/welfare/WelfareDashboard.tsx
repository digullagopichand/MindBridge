import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ArrowRight, Compass, ShieldCheck } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { AnalyticsSummary, Referral } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";

export const WelfareDashboard: React.FC = () => {
  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);

  useEffect(() => {
    Promise.all([
      api.get<Referral[]>("/api/referrals"),
      api.get<AnalyticsSummary>("/api/admin/analytics"),
    ]).then(([r, a]) => {
      setReferrals(r.data);
      setAnalytics(a.data);
    });
  }, []);

  const needsRouting = referrals.filter((r) =>
    ["SUBMITTED", "TRIAGE_COMPLETED", "AWAITING_PROVIDER", "REASSIGNMENT_REQUIRED"].includes(r.status)
  );
  const urgentCases = referrals.filter((r) => r.is_safety_escalated || r.priority === "URGENT");

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Student Welfare Coordination</h1>
          <p className="text-sm text-slate-600">
            Route student support requests to verified university services. Confidential counselling notes stay hidden.
          </p>
        </div>

        <div className="grid sm:grid-cols-3 gap-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 uppercase">
              <Compass className="w-4 h-4 text-amber-600" />
              <span>Needs Routing / Reassignment</span>
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-2">{needsRouting.length}</div>
            <Link to="/welfare/referrals" className="text-xs text-sky-700 font-medium mt-2 inline-flex items-center gap-1 hover:underline">
              <span>Coordinate queue</span>
              <ArrowRight className="w-3 h-3" />
            </Link>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 uppercase">
              <AlertTriangle className="w-4 h-4 text-rose-600" />
              <span>Urgent Safety Escalations</span>
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-2">{urgentCases.length}</div>
            <Link to="/welfare/escalations" className="text-xs text-rose-700 font-medium mt-2 inline-flex items-center gap-1 hover:underline">
              <span>Review urgent cases</span>
              <ArrowRight className="w-3 h-3" />
            </Link>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-5">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 uppercase">
              <ShieldCheck className="w-4 h-4 text-teal-600" />
              <span>Active Support Requests</span>
            </div>
            <div className="text-3xl font-bold text-slate-900 mt-2">
              {analytics?.unresolved_referrals ?? 0}
            </div>
            <span className="text-xs text-slate-500 mt-2 block">Live university queue</span>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6">
          <h2 className="font-semibold text-slate-900 mb-3">Queue Requiring Attention</h2>
          {needsRouting.length === 0 ? (
            <p className="text-sm text-slate-500">All support requests are currently assigned.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {needsRouting.map((r) => (
                <div key={r.id} className="py-3 flex items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-sm text-slate-900">
                        #{r.id} {r.student_name}
                      </span>
                      <StatusBadge status={r.status} />
                      {r.is_safety_escalated && <StatusBadge status="URGENT" />}
                    </div>
                    <p className="text-xs text-slate-500 mt-0.5">{r.concern_summary}</p>
                  </div>
                  <Link
                    to="/welfare/referrals"
                    className="px-3 py-1.5 rounded-lg bg-sky-50 text-sky-800 text-xs font-semibold"
                  >
                    Route
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
};
