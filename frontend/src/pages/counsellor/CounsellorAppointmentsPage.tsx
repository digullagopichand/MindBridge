import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, XCircle } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { Appointment } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { formatLocalTimeRange } from "../../utils/date";
import { useToast } from "../../contexts/ToastContext";

export const CounsellorAppointmentsPage: React.FC = () => {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const { showToast } = useToast();

  const load = () => {
    api.get<Appointment[]>("/api/appointments").then((res) => setAppointments(res.data));
  };

  useEffect(() => {
    load();
  }, []);

  const handleAccept = async (id: number) => {
    await api.post(`/api/appointments/${id}/accept`);
    showToast("Appointment accepted and confirmed", "success");
    load();
  };

  const handleCancel = async (id: number) => {
    await api.post(`/api/appointments/${id}/cancel`, { reason: "Cancelled by provider" });
    showToast("Appointment cancelled", "info");
    load();
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Appointment Management</h1>
          <p className="text-sm text-slate-600">
            Accept slot requests, review confirmed meetings, and open support requests to record sessions.
          </p>
        </div>

        <div className="space-y-3">
          {appointments.length === 0 ? (
            <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-500">
              No appointments found.
            </div>
          ) : (
            appointments.map((a) => (
              <div
                key={a.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-wrap items-center justify-between gap-4"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-slate-900 text-sm">
                      {a.student_name || `Student #${a.student_user_id}`}
                    </span>
                    <StatusBadge status={a.status} />
                  </div>
                  <div className="text-xs text-slate-600 mt-1">
                    {formatLocalTimeRange(a.scheduled_start, a.scheduled_end)} • {a.mode}
                  </div>
                  <Link
                    to={`/staff/referrals/${a.referral_id}`}
                    className="text-xs text-sky-700 hover:underline mt-1 inline-block"
                  >
                    View Support Request #{a.referral_id} (Record Session / Notes)
                  </Link>
                </div>

                <div className="flex gap-2">
                  {["REQUESTED", "RESCHEDULE_REQUESTED"].includes(a.status) && (
                    <button
                      onClick={() => handleAccept(a.id)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-600 text-white text-xs font-semibold"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Accept</span>
                    </button>
                  )}
                  {["REQUESTED", "PROVIDER_OFFERED", "CONFIRMED"].includes(a.status) && (
                    <button
                      onClick={() => handleCancel(a.id)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-rose-200 text-rose-700 text-xs font-semibold"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      <span>Cancel</span>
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
