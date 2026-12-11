import React, { useEffect, useState } from "react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { Referral, SupportProvider } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { ReferralTimeline } from "../../components/ReferralTimeline";
import { useToast } from "../../contexts/ToastContext";

export const WelfareReferralsPage: React.FC<{ urgentOnly?: boolean }> = ({ urgentOnly = false }) => {
  const { showToast } = useToast();
  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [providers, setProviders] = useState<SupportProvider[]>([]);
  const [selected, setSelected] = useState<Referral | null>(null);
  const [assignProviderId, setAssignProviderId] = useState<number | "">("");
  const [coordNote, setCoordNote] = useState("");
  const [studentUpdate, setStudentUpdate] = useState("");

  const load = async (focusId?: number) => {
    const [refRes, provRes] = await Promise.all([
      api.get<Referral[]>("/api/referrals"),
      api.get<SupportProvider[]>("/api/directory/providers"),
    ]);
    const list = urgentOnly
      ? refRes.data.filter(
          (r) => r.is_safety_escalated || r.priority === "URGENT" || r.status === "REASSIGNMENT_REQUIRED"
        )
      : refRes.data;
    setReferrals(list);
    setProviders(provRes.data);
    if (provRes.data.length > 0) setAssignProviderId(provRes.data[0].id);
    setSelected(list.find((r) => r.id === focusId) || list[0] || null);
  };

  useEffect(() => {
    load();
  }, [urgentOnly]);

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !assignProviderId) return;
    try {
      await api.post(`/api/referrals/${selected.id}/assign`, {
        provider_id: Number(assignProviderId),
        student_visible_update:
          studentUpdate || "Routed by Student Welfare Coordinator to a verified support professional.",
        internal_note: coordNote || "Assigned via Welfare Coordination portal.",
      });
      setCoordNote("");
      setStudentUpdate("");
      showToast("Support request routed to verified provider", "success");
      load(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Routing failed", "error");
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            {urgentOnly ? "Safety Escalations & Reassignments" : "Support Request Routing"}
          </h1>
          <p className="text-sm text-slate-600">
            Route student support requests to verified campus providers. Private counselling notes are never shown here.
          </p>
        </div>

        <div className="grid lg:grid-cols-3 gap-6 items-start">
          <div className="bg-white rounded-2xl border border-slate-200 divide-y divide-slate-100">
            {referrals.length === 0 ? (
              <div className="p-6 text-sm text-slate-500">No matching support requests in this queue.</div>
            ) : (
              referrals.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setSelected(r)}
                  className={`w-full text-left p-4 ${
                    selected?.id === r.id ? "bg-sky-50" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900">
                      #{r.id} {r.student_name}
                    </span>
                    <StatusBadge status={r.status} />
                  </div>
                  <div className="text-xs text-slate-500 mt-1">
                    {r.triage_primary_label || r.category_name} • {r.priority}
                  </div>
                </button>
              ))
            )}
          </div>

          {selected && (
            <div className="lg:col-span-2 space-y-6">
              <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">
                      Support Request #{selected.id} — {selected.student_name}
                    </h2>
                    <p className="text-xs text-slate-500">
                      Request ID: #{selected.id} • Current Provider: {selected.provider_name || "Unassigned"}
                    </p>
                  </div>
                  <StatusBadge status={selected.status} />
                </div>

                {selected.concern_summary && (
                  <div className="bg-slate-50 rounded-xl p-3.5 border border-slate-200 text-sm text-slate-700">
                    {selected.concern_summary}
                  </div>
                )}

                <form onSubmit={handleAssign} className="p-4 rounded-2xl bg-sky-50 border border-sky-200 space-y-3">
                  <div className="text-sm font-semibold text-sky-950">
                    Route / Reassign to Verified Provider
                  </div>
                  <select
                    value={assignProviderId}
                    onChange={(e) => setAssignProviderId(Number(e.target.value))}
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
                  >
                    {providers.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.full_name} — {p.designation} ({p.available_slots_count} open slots)
                      </option>
                    ))}
                  </select>
                  <input
                    type="text"
                    value={studentUpdate}
                    onChange={(e) => setStudentUpdate(e.target.value)}
                    placeholder="Optional update message visible to student..."
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                  />
                  <input
                    type="text"
                    value={coordNote}
                    onChange={(e) => setCoordNote(e.target.value)}
                    placeholder="Internal coordination note (hidden from student)..."
                    className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                  />
                  <button
                    type="submit"
                    className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
                  >
                    Assign / Route Support Request
                  </button>
                </form>
              </div>

              <div className="bg-white rounded-2xl border border-slate-200 p-6">
                <h3 className="text-base font-semibold text-slate-900 mb-3">Support Request History</h3>
                <ReferralTimeline history={selected.history} showInternalNotes />
              </div>
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
};
