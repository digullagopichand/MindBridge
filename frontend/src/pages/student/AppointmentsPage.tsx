import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Calendar, CheckCircle2, XCircle } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { Appointment } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { formatLocalTimeRange } from "../../utils/date";
import { useToast } from "../../contexts/ToastContext";

export const AppointmentsPage: React.FC = () => {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  const load = () => {
    setLoading(true);
    api
      .get<Appointment[]>("/api/appointments")
      .then((res) => setAppointments(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const handleConfirm = async (id: number) => {
    await api.post(`/api/appointments/${id}/confirm`);
    showToast("Appointment confirmed", "success");
    load();
  };

  const handleCancel = async (id: number) => {
    await api.post(`/api/appointments/${id}/cancel`, { reason: "Cancelled by student" });
    showToast("Appointment cancelled and slot released", "info");
    load();
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Your Appointments</h1>
          <p className="text-sm text-slate-600">
            All times are displayed in your local timezone.
          </p>
        </div>

        {loading ? (
          <div className="text-sm text-slate-500">Loading appointments...</div>
        ) : appointments.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center">
            <Calendar className="w-8 h-8 text-slate-300 mx-auto mb-2" />
            <p className="text-sm font-medium text-slate-700">No appointments booked yet</p>
            <p className="text-xs text-slate-500 mt-1">
              Open an accepted support request in Support Requests to pick an available time slot.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {appointments.map((a) => (
              <div
                key={a.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-slate-900 text-sm">
                      {formatLocalTimeRange(a.scheduled_start, a.scheduled_end)}
                    </span>
                    <StatusBadge status={a.status} />
                  </div>
                  <div className="text-xs text-slate-600 mt-1">
                    Provider: <strong>{a.provider_name || "Support Professional"}</strong> • Mode:{" "}
                    {a.mode} • {a.location_or_link || "Details upon confirmation"}
                  </div>
                  <Link
                    to={`/student/referrals/${a.referral_id}`}
                    className="text-xs text-sky-700 hover:underline mt-1 inline-block"
                  >
                    View Support Request #{a.referral_id}
                  </Link>
                </div>

                <div className="flex items-center gap-2">
                  {["PROVIDER_OFFERED", "RESCHEDULED"].includes(a.status) && (
                    <button
                      onClick={() => handleConfirm(a.id)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-teal-600 text-white text-xs font-semibold"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      <span>Confirm</span>
                    </button>
                  )}
                  {["REQUESTED", "PROVIDER_OFFERED", "CONFIRMED"].includes(a.status) && (
                    <button
                      onClick={() => handleCancel(a.id)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl border border-rose-200 text-rose-700 text-xs font-semibold hover:bg-rose-50"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      <span>Cancel</span>
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
