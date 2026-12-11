import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Award, CheckCircle2, History, Lock, ShieldCheck, Sparkles } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { EngagementSummary } from "../../types";
import { formatLocalDateTime } from "../../utils/date";

const EARNING_GUIDE = [
  { label: "Attend a completed support meeting", points: 50 },
  { label: "Complete an agreed follow-up meeting", points: 30 },
  { label: "Complete a weekly personal goal", points: 20 },
  { label: "Complete a self-care learning module", points: 15 },
  { label: "Complete a wellbeing activity", points: 10 },
];

export const RewardsPage: React.FC = () => {
  const [summary, setSummary] = useState<EngagementSummary | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<EngagementSummary>("/api/engagement/summary")
      .then((res) => setSummary(res.data))
      .finally(() => setLoading(false));
  }, []);

  const earnedCount = summary?.badges.filter((b) => b.earned).length ?? 0;

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Rewards & Personal Progress</h1>
            <p className="text-sm text-slate-600">
              Track your positive engagement milestones, badges, and activity history.
            </p>
          </div>
          <Link
            to="/student/wellbeing"
            className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
          >
            Open Wellbeing & Goals
          </Link>
        </div>

        {/* Fair & Ethical Notice */}
        <div className="bg-sky-50 border border-sky-200 rounded-2xl p-4 flex items-start gap-3">
          <ShieldCheck className="w-5 h-5 text-sky-700 shrink-0 mt-0.5" />
          <div className="text-xs text-sky-950 leading-relaxed">
            <strong>Positive Engagement Only:</strong> Points celebrate showing up for yourself and
            completing verified activities. Points are never awarded for disclosing personal concerns,
            and never affect support priority, counsellor matching, or access to campus services.
          </div>
        </div>

        {loading || !summary ? (
          <div className="text-sm text-slate-500">Loading your progress...</div>
        ) : (
          <>
            {/* Top Summary + How to Earn */}
            <div className="grid lg:grid-cols-3 gap-6">
              <div className="bg-gradient-to-br from-sky-700 to-teal-700 rounded-2xl p-6 text-white flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase text-sky-100">
                    <Award className="w-4 h-4 text-amber-300" />
                    <span>Total Reward Points</span>
                  </div>
                  <div className="text-4xl font-bold mt-2">{summary.total_points}</div>
                </div>
                <div className="mt-6 text-xs text-sky-100">
                  {earnedCount} of {summary.badges.length} achievement badges unlocked •{" "}
                  {summary.transactions.length} verified reward{summary.transactions.length === 1 ? "" : "s"}
                </div>
              </div>

              <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6">
                <h2 className="text-base font-semibold text-slate-900 mb-3">
                  How Points Are Earned (Verified Completion Only)
                </h2>
                <div className="grid sm:grid-cols-2 gap-2.5">
                  {EARNING_GUIDE.map((item) => (
                    <div
                      key={item.label}
                      className="flex items-center justify-between gap-2 p-3 rounded-xl bg-slate-50 border border-slate-200"
                    >
                      <span className="text-xs font-medium text-slate-700">{item.label}</span>
                      <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold shrink-0">
                        +{item.points}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Achievement Badges */}
            <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-amber-500" />
                <span>Achievement Badges</span>
              </h2>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {summary.badges.map((b) => (
                  <div
                    key={b.key}
                    className={`p-4 rounded-xl border ${
                      b.earned
                        ? "bg-amber-50/60 border-amber-200"
                        : "bg-slate-50 border-slate-200 opacity-85"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-sm text-slate-900">{b.title}</span>
                      {b.earned ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                      ) : (
                        <Lock className="w-4 h-4 text-slate-400 shrink-0" />
                      )}
                    </div>
                    <p className="text-xs text-slate-600 mt-1">{b.description}</p>
                    <div className="text-[11px] font-semibold text-slate-500 mt-2">
                      {b.earned ? "Earned" : `Progress: ${b.progress}`}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Transaction History & Personal Activity History */}
            <div className="grid lg:grid-cols-2 gap-6">
              <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
                <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                  <Award className="w-4 h-4 text-teal-600" />
                  <span>Points Transaction History</span>
                </h2>
                {summary.transactions.length === 0 ? (
                  <p className="text-xs text-slate-500">No points earned yet.</p>
                ) : (
                  <div className="divide-y divide-slate-100">
                    {summary.transactions.map((tx) => (
                      <div key={tx.id} className="py-3 flex items-center justify-between gap-3">
                        <div>
                          <div className="text-sm font-semibold text-slate-900">{tx.title}</div>
                          <div className="text-xs text-slate-500">
                            {tx.description} • {formatLocalDateTime(tx.created_at)}
                          </div>
                        </div>
                        <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-bold shrink-0">
                          +{tx.points}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
                <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                  <History className="w-4 h-4 text-sky-600" />
                  <span>Personal Activity History</span>
                </h2>
                {summary.activity_history.length === 0 ? (
                  <p className="text-xs text-slate-500">No recent activities yet.</p>
                ) : (
                  <div className="divide-y divide-slate-100">
                    {summary.activity_history.map((item, idx) => (
                      <div key={idx} className="py-3 flex items-center justify-between gap-3">
                        <div>
                          <div className="text-sm font-semibold text-slate-900">{item.title}</div>
                          <div className="text-xs text-slate-500">
                            {item.detail} • {formatLocalDateTime(item.created_at)}
                          </div>
                        </div>
                        {item.points_earned && (
                          <span className="text-xs font-bold text-teal-700 shrink-0">
                            +{item.points_earned} pts
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </DashboardLayout>
  );
};
