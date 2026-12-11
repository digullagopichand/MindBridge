import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CalendarPlus, CheckCircle2 } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { FollowUp } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { formatLocalDateTime } from "../../utils/date";
import { useToast } from "../../contexts/ToastContext";

export const CounsellorFollowUpsPage: React.FC = () => {
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const { showToast } = useToast();

  const load = () => {
    api.get<FollowUp[]>("/api/appointments/follow-ups").then((res) => setFollowUps(res.data));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCompleteFollowUp = async (id: number) => {
    try {
      await api.post(`/api/appointments/follow-ups/${id}/complete`);
      showToast("Follow-up marked completed", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not complete follow-up", "error");
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Follow-Up Requests & Schedule</h1>
          <p className="text-sm text-slate-600">
            Schedule follow-up meetings or mark completed follow-ups from the linked support request.
          </p>
        </div>

        <div className="space-y-3">
          {followUps.length === 0 ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-500">
              No follow-up requests yet.
            </div>
          ) : (
            followUps.map((f) => (
              <div
                key={f.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-wrap items-center justify-between gap-4"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-sm text-slate-900">
                      Follow-Up #{f.id} • Request ID #{f.referral_id}
                    </span>
                    <StatusBadge status={f.status} />
                  </div>
                  <p className="text-xs text-slate-700 mt-1">{f.reason}</p>
                  <div className="text-[11px] text-slate-500 mt-1">
                    Created: {formatLocalDateTime(f.created_at)}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    to={`/staff/referrals/${f.referral_id}`}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-sky-50 text-sky-800 text-xs font-semibold hover:bg-sky-100"
                  >
                    <CalendarPlus className="w-3.5 h-3.5" />
                    <span>View Support Request</span>
                  </Link>
                  {["REQUESTED", "SCHEDULED"].includes(f.status) && (
                    <button
                      onClick={() => handleCompleteFollowUp(f.id)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Complete Follow-Up</span>
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </DashboardLayout>
  );
};
