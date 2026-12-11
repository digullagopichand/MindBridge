import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { CalendarPlus, CheckCircle2, Clock, RefreshCw, XCircle } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { AvailabilitySlot, Referral } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { ReferralTimeline } from "../../components/ReferralTimeline";
import { RequestProgressBar } from "../../components/RequestProgressBar";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { useToast } from "../../contexts/ToastContext";
import { formatLocalDateTime, formatLocalTimeRange } from "../../utils/date";

export const ReferralsPage: React.FC = () => {
  const { id } = useParams<{ id?: string }>();
  const { showToast } = useToast();

  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [selected, setSelected] = useState<Referral | null>(null);
  const [slots, setSlots] = useState<AvailabilitySlot[]>([]);
  const [selectedSlotId, setSelectedSlotId] = useState<number | "">("");
  const [apptMode, setApptMode] = useState("ONLINE");
  const [followUpReason, setFollowUpReason] = useState("");
  const [cancelConfirmOpen, setCancelConfirmOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadReferrals = async (focusId?: number) => {
    setLoading(true);
    try {
      const { data } = await api.get<Referral[]>("/api/referrals");
      setReferrals(data);
      const targetId = focusId ?? (id ? Number(id) : data[0]?.id);
      const found = data.find((r) => r.id === targetId) || data[0] || null;
      setSelected(found);
      if (found?.provider_id) {
        const slotRes = await api.get<AvailabilitySlot[]>(
          `/api/directory/providers/${found.provider_id}/slots`
        );
        setSlots(slotRes.data);
        if (slotRes.data.length > 0) setSelectedSlotId(slotRes.data[0].id);
      } else {
        setSlots([]);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReferrals(id ? Number(id) : undefined);
  }, [id]);

  const handleSelectReferral = async (ref: Referral) => {
    setSelected(ref);
    if (ref.provider_id) {
      const { data } = await api.get<AvailabilitySlot[]>(
        `/api/directory/providers/${ref.provider_id}/slots`
      );
      setSlots(data);
      setSelectedSlotId(data[0]?.id || "");
    } else {
      setSlots([]);
    }
  };

  const handleRequestAppointment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !selectedSlotId) return;
    try {
      await api.post("/api/appointments/request", {
        referral_id: selected.id,
        availability_slot_id: Number(selectedSlotId),
        mode: apptMode,
      });
      showToast("Appointment requested. Waiting for counsellor confirmation.", "success");
      loadReferrals(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not book slot", "error");
    }
  };

  const handleConfirmOfferedAppt = async (apptId: number) => {
    try {
      await api.post(`/api/appointments/${apptId}/confirm`);
      showToast("Appointment confirmed!", "success");
      loadReferrals(selected?.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not confirm appointment", "error");
    }
  };

  const handleCancelReferral = async () => {
    if (!selected) return;
    setCancelConfirmOpen(false);
    try {
      await api.post(`/api/referrals/${selected.id}/cancel`);
      showToast("Support request cancelled.", "info");
      loadReferrals(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Cancellation failed", "error");
    }
  };

  const handleRequestFollowUp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !followUpReason.trim()) return;
    try {
      await api.post("/api/appointments/follow-ups", {
        referral_id: selected.id,
        reason: followUpReason.trim(),
      });
      setFollowUpReason("");
      showToast("Follow-up request sent to your counsellor.", "success");
      loadReferrals(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not request follow-up", "error");
    }
  };

  const canRequestSlot =
    selected &&
    selected.provider_id &&
    ["PROVIDER_ASSIGNED", "ACCEPTED", "APPOINTMENT_PENDING", "FOLLOW_UP_REQUIRED"].includes(
      selected.status
    );

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Your Support Requests</h1>
            <p className="text-sm text-slate-600">
              Track your request status, book sessions, and request follow-ups.
            </p>
          </div>
          <button
            onClick={() => loadReferrals(selected?.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-300 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Refresh</span>
          </button>
        </div>

        {loading ? (
          <div className="text-sm text-slate-500">Loading support requests...</div>
        ) : referrals.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center">
            <Clock className="w-8 h-8 text-slate-300 mx-auto mb-2" />
            <p className="text-sm font-medium text-slate-700">No support requests yet</p>
            <p className="text-xs text-slate-500 mt-1">
              Submit a short support form whenever you would like to speak with campus staff.
            </p>
          </div>
        ) : (
          <div className="grid lg:grid-cols-3 gap-6 items-start">
            {/* Support Request List */}
            <div className="bg-white rounded-2xl border border-slate-200 divide-y divide-slate-100">
              {referrals.map((r) => (
                <button
                  key={r.id}
                  onClick={() => handleSelectReferral(r)}
                  className={`w-full text-left p-4 transition-colors ${
                    selected?.id === r.id ? "bg-sky-50/80" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-900">Request #{r.id}</span>
                    <StatusBadge status={r.status} />
                  </div>
                  <div className="text-xs text-slate-600 mt-1">
                    {r.triage_primary_label || r.category_name || "Wellbeing Support"}
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">
                    {r.provider_name || "Awaiting coordinator"}
                  </div>
                </button>
              ))}
            </div>

            {/* Selected Detail */}
            {selected && (
              <div className="lg:col-span-2 space-y-6">
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <h2 className="text-xl font-bold text-slate-900">
                          Support Request #{selected.id}
                        </h2>
                        <StatusBadge status={selected.status} />
                        {selected.is_safety_escalated && <StatusBadge status="URGENT" />}
                      </div>
                      <p className="text-sm text-slate-600 mt-1">
                        Request ID: <strong>#{selected.id}</strong> • Category:{" "}
                        <strong>{selected.category_name || selected.triage_primary_label}</strong> •
                        Counsellor: <strong>{selected.provider_name || "Awaiting assignment"}</strong>
                      </p>
                    </div>
                    {!["CANCELLED", "CLOSED", "SUPPORT_COMPLETED"].includes(selected.status) && (
                      <button
                        onClick={() => setCancelConfirmOpen(true)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-rose-200 text-rose-700 text-xs font-medium hover:bg-rose-50"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                        <span>Cancel Support Request</span>
                      </button>
                    )}
                  </div>

                  <div className="bg-slate-50 rounded-xl p-4 border border-slate-200">
                    <div className="text-xs font-semibold text-slate-500 uppercase mb-2">
                      Request Progress
                    </div>
                    <RequestProgressBar status={selected.status} />
                  </div>

                  {selected.concern_summary && (
                    <div className="bg-slate-50 rounded-xl p-3.5 border border-slate-200 text-sm text-slate-700">
                      <div className="text-xs font-semibold text-slate-500 uppercase mb-1">
                        Your Summary
                      </div>
                      {selected.concern_summary}
                    </div>
                  )}

                  {/* Appointments attached to this support request */}
                  {selected.appointments.length > 0 && (
                    <div className="space-y-2">
                      <h3 className="text-sm font-semibold text-slate-900">Appointments</h3>
                      {selected.appointments.map((a) => (
                        <div
                          key={a.id}
                          className="p-3.5 rounded-xl border border-slate-200 bg-white flex flex-wrap items-center justify-between gap-3"
                        >
                          <div>
                            <div className="flex items-center gap-2">
                              <span className="text-sm font-semibold text-slate-900">
                                {formatLocalTimeRange(a.scheduled_start, a.scheduled_end)}
                              </span>
                              <StatusBadge status={a.status} />
                            </div>
                            <div className="text-xs text-slate-500 mt-0.5">
                              {a.mode} • {a.location_or_link || "Campus / Video"}
                            </div>
                          </div>
                          {["PROVIDER_OFFERED", "RESCHEDULED"].includes(a.status) && (
                            <button
                              onClick={() => handleConfirmOfferedAppt(a.id)}
                              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-teal-600 text-white text-xs font-semibold"
                            >
                              <CheckCircle2 className="w-3.5 h-3.5" />
                              <span>Confirm Appointment</span>
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Book an available slot */}
                  {canRequestSlot && (
                    <form
                      onSubmit={handleRequestAppointment}
                      className="p-4 rounded-2xl bg-sky-50/70 border border-sky-200 space-y-3"
                    >
                      <div className="flex items-center gap-2 text-sm font-semibold text-sky-900">
                        <CalendarPlus className="w-4 h-4 text-sky-700" />
                        <span>Pick an Appointment Slot</span>
                      </div>
                      {slots.length === 0 ? (
                        <p className="text-xs text-slate-600">
                          No open slots are listed right now. Check back soon or wait for your
                          counsellor to offer a time.
                        </p>
                      ) : (
                        <div className="grid sm:grid-cols-3 gap-3">
                          <select
                            value={selectedSlotId}
                            onChange={(e) => setSelectedSlotId(Number(e.target.value))}
                            className="sm:col-span-2 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                          >
                            {slots.map((s) => (
                              <option key={s.id} value={s.id}>
                                {formatLocalTimeRange(s.start_time, s.end_time)} ({s.mode})
                              </option>
                            ))}
                          </select>
                          <select
                            value={apptMode}
                            onChange={(e) => setApptMode(e.target.value)}
                            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                          >
                            <option value="ONLINE">Online</option>
                            <option value="IN_PERSON">In-person</option>
                          </select>
                        </div>
                      )}
                      {slots.length > 0 && (
                        <button
                          type="submit"
                          className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
                        >
                          Book Selected Slot
                        </button>
                      )}
                    </form>
                  )}

                  {/* Session Outcomes */}
                  {selected.sessions.length > 0 && (
                    <div className="space-y-2">
                      <h3 className="text-sm font-semibold text-slate-900">Session Notes for You</h3>
                      {selected.sessions.map((s) => (
                        <div key={s.id} className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-sm">
                          <div className="text-xs font-semibold text-emerald-900">
                            Attendance: {s.attendance_status} • Support Completed:{" "}
                            {s.support_delivered ? "Yes" : "Pending"}
                          </div>
                          {s.session_summary_for_student && (
                            <p className="text-xs text-emerald-950 mt-1">
                              {s.session_summary_for_student}
                            </p>
                          )}
                          {s.session_completed_at && (
                            <div className="text-[11px] text-emerald-700 mt-1">
                              Completed: {formatLocalDateTime(s.session_completed_at)}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Follow-up Request */}
                  {["SUPPORT_COMPLETED", "FOLLOW_UP_REQUIRED", "CLOSED"].includes(selected.status) && (
                    <form
                      onSubmit={handleRequestFollowUp}
                      className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-2"
                    >
                      <label className="block text-xs font-semibold text-slate-800">
                        Request a Follow-Up Meeting
                      </label>
                      <div className="flex flex-col sm:flex-row gap-2">
                        <input
                          type="text"
                          required
                          value={followUpReason}
                          onChange={(e) => setFollowUpReason(e.target.value)}
                          placeholder="Briefly share what you'd like to check in on..."
                          className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                        />
                        <button
                          type="submit"
                          className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold shrink-0"
                        >
                          Request Follow-Up
                        </button>
                      </div>
                    </form>
                  )}
                </div>

                {/* Visual Timeline */}
                <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
                  <h3 className="text-base font-semibold text-slate-900 mb-4">
                    Support Request Timeline
                  </h3>
                  <ReferralTimeline history={selected.history} showInternalNotes={false} />
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      <ConfirmDialog
        open={cancelConfirmOpen}
        title="Cancel this support request?"
        description="Any uncompleted booked slot will be released. You can submit a new support request anytime."
        confirmLabel="Yes, Cancel Support Request"
        danger
        onConfirm={handleCancelReferral}
        onCancel={() => setCancelConfirmOpen(false)}
      />
    </DashboardLayout>
  );
};
