import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import {
  Archive,
  CalendarPlus,
  CheckCircle2,
  Lock,
  PlayCircle,
  RotateCcw,
  XCircle,
} from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import { useAuth } from "../../contexts/AuthContext";
import api from "../../services/api";
import { AvailabilitySlot, Referral } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { ReferralTimeline } from "../../components/ReferralTimeline";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { useToast } from "../../contexts/ToastContext";
import { formatLocalTimeRange } from "../../utils/date";
import { formatRoleLabel } from "../../utils/roles";

export const CounsellorReferralsPage: React.FC = () => {
  const { id } = useParams<{ id?: string }>();
  const { user, departmentName, permissions } = useAuth();
  const { showToast } = useToast();

  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [selected, setSelected] = useState<Referral | null>(null);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [openSlots, setOpenSlots] = useState<AvailabilitySlot[]>([]);
  const [offerSlotId, setOfferSlotId] = useState<number | "">("");
  const [offerMode, setOfferMode] = useState("ONLINE");
  const [declineReason, setDeclineReason] = useState("");
  const [progressNote, setProgressNote] = useState("");
  const [followUpReason, setFollowUpReason] = useState("");
  const [closeConfirmOpen, setCloseConfirmOpen] = useState(false);

  // Session completion form fields
  const [activeApptId, setActiveApptId] = useState<number | null>(null);
  const [attendance, setAttendance] = useState("ATTENDED");
  const [supportDelivered, setSupportDelivered] = useState(true);
  const [studentSummary, setStudentSummary] = useState("");
  const [confidentialNotes, setConfidentialNotes] = useState("");
  const [nextStep, setNextStep] = useState("SUPPORT_COMPLETED");

  const load = async (focusId?: number) => {
    const [refRes, slotRes] = await Promise.all([
      api.get<Referral[]>("/api/referrals"),
      api.get<AvailabilitySlot[]>("/api/appointments/availability"),
    ]);
    setReferrals(refRes.data);
    const available = slotRes.data.filter((s) => !s.is_booked);
    setOpenSlots(available);
    if (available.length > 0) setOfferSlotId(available[0].id);

    const targetId = focusId ?? (id ? Number(id) : refRes.data[0]?.id);
    setSelected(refRes.data.find((r) => r.id === targetId) || refRes.data[0] || null);
  };

  useEffect(() => {
    load(id ? Number(id) : undefined);
  }, [id]);

  const handleRespond = async (accept: boolean) => {
    if (!selected) return;
    try {
      await api.post(`/api/referrals/${selected.id}/respond`, {
        accept,
        reason: accept ? undefined : declineReason || "Schedule capacity full",
        student_visible_update: accept
          ? "I have accepted your support request and am ready to schedule a meeting."
          : undefined,
      });
      showToast(
        accept ? "Support request accepted" : "Support request declined for reassignment",
        "success"
      );
      load(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Action failed", "error");
    }
  };

  const handleOfferSlot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !offerSlotId) return;
    try {
      await api.post("/api/appointments/offer", {
        referral_id: selected.id,
        availability_slot_id: Number(offerSlotId),
        mode: offerMode,
      });
      showToast("Meeting slot offered to student", "success");
      load(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not offer slot", "error");
    }
  };

  const handleAcceptAppt = async (apptId: number) => {
    await api.post(`/api/appointments/${apptId}/accept`);
    showToast("Appointment confirmed!", "success");
    load(selected?.id);
  };

  const handleStartSession = async () => {
    if (!selected) return;
    try {
      await api.post(`/api/referrals/${selected.id}/status`, {
        new_status: "SUPPORT_IN_PROGRESS",
        student_visible_update: progressNote || "Your support session is underway.",
        internal_note: `Session started by ${formatRoleLabel(user?.role)}.`,
      });
      setProgressNote("");
      showToast("Session started", "success");
      load(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not start session", "error");
    }
  };

  const handleRecordSession = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeApptId) return;
    try {
      await api.post(`/api/appointments/${activeApptId}/session`, {
        attendance_status: attendance,
        support_delivered: supportDelivered,
        session_summary_for_student: studentSummary || undefined,
        confidential_notes: confidentialNotes || undefined,
        recommended_next_step: nextStep,
      });
      showToast("Session completion recorded securely", "success");
      setActiveApptId(null);
      setStudentSummary("");
      setConfidentialNotes("");
      load(selected?.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not record session", "error");
    }
  };

  const handleOfferFollowUp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !followUpReason.trim()) return;
    try {
      await api.post("/api/appointments/follow-ups", {
        referral_id: selected.id,
        reason: followUpReason.trim(),
      });
      setFollowUpReason("");
      showToast("Follow-up offered to student", "success");
      load(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not offer follow-up", "error");
    }
  };

  const handleCloseSupportRequest = async () => {
    if (!selected) return;
    setCloseConfirmOpen(false);
    try {
      await api.post(`/api/referrals/${selected.id}/status`, {
        new_status: "CLOSED",
        student_visible_update: "Support request closed. You can submit a new support request anytime.",
        internal_note: `Closed by ${formatRoleLabel(user?.role)}.`,
      });
      showToast("Support request closed", "success");
      load(selected.id);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not close support request", "error");
    }
  };

  const filteredReferrals = referrals.filter((r) => {
    if (statusFilter === "NEW")
      return ["PROVIDER_ASSIGNED", "AWAITING_PROVIDER"].includes(r.status);
    if (statusFilter === "IN_PROGRESS") return r.status === "SUPPORT_IN_PROGRESS";
    if (statusFilter === "FOLLOW_UP")
      return ["FOLLOW_UP_REQUIRED", "FOLLOW_UP_SCHEDULED"].includes(r.status);
    if (statusFilter === "CLOSED") return ["SUPPORT_COMPLETED", "CLOSED"].includes(r.status);
    return true;
  });

  const canCloseEscalated =
    !selected?.is_safety_escalated || Boolean(permissions.can_handle_safety_escalation);

  const canClose =
    selected &&
    canCloseEscalated &&
    ["ACCEPTED", "SUPPORT_IN_PROGRESS", "SUPPORT_COMPLETED", "FOLLOW_UP_REQUIRED", "FOLLOW_UP_SCHEDULED"].includes(
      selected.status
    );

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              {departmentName ? `${departmentName} Requests` : "Department Support Requests"}
            </h1>
            <p className="text-sm text-slate-600">
              {formatRoleLabel(user?.role)} • Accept requests, schedule appointments, update statuses, and record completion.
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {[
              { key: "ALL", label: "All" },
              { key: "NEW", label: "New" },
              { key: "IN_PROGRESS", label: "In Progress" },
              { key: "FOLLOW_UP", label: "Follow-Up" },
              { key: "CLOSED", label: "Completed / Closed" },
            ].map((f) => (
              <button
                key={f.key}
                onClick={() => setStatusFilter(f.key)}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                  statusFilter === f.key
                    ? "bg-sky-600 text-white border-sky-600"
                    : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid lg:grid-cols-3 gap-6 items-start">
          <div className="bg-white rounded-2xl border border-slate-200 divide-y divide-slate-100">
            {filteredReferrals.length === 0 ? (
              <div className="p-6 text-sm text-slate-500">No matching support requests.</div>
            ) : (
              filteredReferrals.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setSelected(r)}
                  className={`w-full text-left p-4 ${
                    selected?.id === r.id ? "bg-sky-50" : "hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm text-slate-900">
                      #{r.id} {r.student_name}
                    </span>
                    <StatusBadge status={r.status} />
                  </div>
                  <div className="text-xs text-slate-500 mt-1">
                    {r.triage_primary_label || r.category_name} • Priority: {r.priority}
                  </div>
                </button>
              ))
            )}
          </div>

          {selected && (
            <div className="lg:col-span-2 space-y-6">
              <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <h2 className="text-xl font-bold text-slate-900">
                      Support Request #{selected.id} — {selected.student_name}
                    </h2>
                    <p className="text-xs text-slate-500">
                      Request ID: #{selected.id} • {selected.student_email} • Consent Granted:{" "}
                      {selected.student_consent_granted ? "Yes" : "No"}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge status={selected.status} />
                    {canClose && (
                      <button
                        onClick={() => setCloseConfirmOpen(true)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 text-slate-700 text-xs font-semibold hover:bg-slate-100"
                      >
                        <Archive className="w-3.5 h-3.5" />
                        <span>Close Support Request</span>
                      </button>
                    )}
                  </div>
                </div>

                {selected.concern_summary && (
                  <div className="bg-slate-50 rounded-xl p-4 border border-slate-200 text-sm text-slate-800">
                    <div className="text-xs font-semibold text-slate-500 uppercase mb-1">
                      Student Summary (Consented)
                    </div>
                    {selected.concern_summary}
                  </div>
                )}

                {/* Action: Accept or Decline New Support Request */}
                {["PROVIDER_ASSIGNED", "AWAITING_PROVIDER"].includes(selected.status) && (
                  <div className="p-4 rounded-2xl bg-indigo-50 border border-indigo-200 space-y-3">
                    <div className="text-sm font-semibold text-indigo-950">
                      Action Required: Accept or Decline Support Request
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={() => handleRespond(true)}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                      >
                        <CheckCircle2 className="w-4 h-4" />
                        <span>Accept Request</span>
                      </button>
                      <input
                        type="text"
                        value={declineReason}
                        onChange={(e) => setDeclineReason(e.target.value)}
                        placeholder="Reason if declining..."
                        className="rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs"
                      />
                      <button
                        onClick={() => handleRespond(false)}
                        className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl border border-rose-300 bg-white text-rose-700 text-xs font-semibold hover:bg-rose-50"
                      >
                        <XCircle className="w-4 h-4" />
                        <span>Decline & Reassign</span>
                      </button>
                    </div>
                  </div>
                )}

                {/* Action: Start Session */}
                {["APPOINTMENT_SCHEDULED", "FOLLOW_UP_SCHEDULED"].includes(selected.status) && (
                  <div className="p-4 rounded-2xl bg-blue-50 border border-blue-200 flex flex-wrap gap-2 items-center">
                    <input
                      type="text"
                      value={progressNote}
                      onChange={(e) => setProgressNote(e.target.value)}
                      placeholder="Optional student update when starting session..."
                      className="flex-1 min-w-[200px] rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs"
                    />
                    <button
                      onClick={handleStartSession}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
                    >
                      <PlayCircle className="w-4 h-4" />
                      <span>Start Session</span>
                    </button>
                  </div>
                )}

                {/* Action: Schedule Another Meeting / Offer Slot */}
                {[
                  "ACCEPTED",
                  "APPOINTMENT_PENDING",
                  "SUPPORT_COMPLETED",
                  "FOLLOW_UP_REQUIRED",
                ].includes(selected.status) && (
                  <form
                    onSubmit={handleOfferSlot}
                    className="p-4 rounded-2xl bg-sky-50 border border-sky-200 space-y-3"
                  >
                    <div className="flex items-center gap-2 text-sm font-semibold text-sky-900">
                      <CalendarPlus className="w-4 h-4" />
                      <span>Schedule / Offer Meeting Slot</span>
                    </div>
                    {openSlots.length === 0 ? (
                      <p className="text-xs text-slate-600">
                        No open availability slots right now. Publish slots in your Availability Calendar first.
                      </p>
                    ) : (
                      <>
                        <div className="grid sm:grid-cols-3 gap-2">
                          <select
                            value={offerSlotId}
                            onChange={(e) => setOfferSlotId(Number(e.target.value))}
                            className="sm:col-span-2 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                          >
                            {openSlots.map((s) => (
                              <option key={s.id} value={s.id}>
                                {formatLocalTimeRange(s.start_time, s.end_time)} ({s.mode})
                              </option>
                            ))}
                          </select>
                          <select
                            value={offerMode}
                            onChange={(e) => setOfferMode(e.target.value)}
                            className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                          >
                            <option value="ONLINE">Online</option>
                            <option value="IN_PERSON">In-person</option>
                          </select>
                        </div>
                        <button
                          type="submit"
                          className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
                        >
                          Schedule Meeting Slot
                        </button>
                      </>
                    )}
                  </form>
                )}

                {/* Appointments & Session Completion */}
                {selected.appointments.length > 0 && (
                  <div className="space-y-3">
                    <h3 className="text-sm font-semibold text-slate-900">Appointments</h3>
                    {selected.appointments.map((a) => (
                      <div
                        key={a.id}
                        className="p-4 rounded-xl border border-slate-200 flex flex-wrap items-center justify-between gap-3"
                      >
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-semibold text-slate-900">
                              {formatLocalTimeRange(a.scheduled_start, a.scheduled_end)}
                            </span>
                            <StatusBadge status={a.status} />
                          </div>
                          <div className="text-xs text-slate-500 mt-0.5">
                            {a.mode} • {a.location_or_link}
                          </div>
                        </div>

                        <div className="flex gap-2">
                          {["REQUESTED", "RESCHEDULE_REQUESTED"].includes(a.status) && (
                            <button
                              onClick={() => handleAcceptAppt(a.id)}
                              className="px-3.5 py-1.5 rounded-lg bg-teal-600 text-white text-xs font-semibold"
                            >
                              Accept & Confirm
                            </button>
                          )}
                          {a.status === "CONFIRMED" && (
                            <button
                              onClick={() => setActiveApptId(a.id)}
                              className="px-3.5 py-1.5 rounded-lg bg-sky-600 text-white text-xs font-semibold"
                            >
                              Record Session Completion
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* Record Session Modal/Form */}
                {activeApptId && (
                  <form
                    onSubmit={handleRecordSession}
                    className="p-5 rounded-2xl bg-slate-50 border-2 border-sky-300 space-y-3"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-bold text-slate-900">
                        Record Session Completion (Appointment #{activeApptId})
                      </span>
                      <button
                        type="button"
                        onClick={() => setActiveApptId(null)}
                        className="text-xs text-slate-500"
                      >
                        Cancel
                      </button>
                    </div>
                    <div className="grid sm:grid-cols-3 gap-3">
                      <select
                        value={attendance}
                        onChange={(e) => setAttendance(e.target.value)}
                        className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                      >
                        <option value="ATTENDED">Attended</option>
                        <option value="NO_SHOW">No-Show</option>
                      </select>
                      <select
                        value={nextStep}
                        onChange={(e) => setNextStep(e.target.value)}
                        className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                      >
                        <option value="SUPPORT_COMPLETED">Support Completed</option>
                        <option value="FOLLOW_UP_REQUIRED">Follow-Up Required</option>
                        {canCloseEscalated && <option value="CLOSED">Close Support Request</option>}
                      </select>
                      <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
                        <input
                          type="checkbox"
                          checked={supportDelivered}
                          onChange={(e) => setSupportDelivered(e.target.checked)}
                        />
                        <span>Support Delivered</span>
                      </label>
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-slate-700 mb-1">
                        Student-Visible Session Summary (Shared with Student)
                      </label>
                      <textarea
                        rows={2}
                        value={studentSummary}
                        onChange={(e) => setStudentSummary(e.target.value)}
                        placeholder="Helpful next steps visible to the student..."
                        className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                      />
                    </div>
                    {permissions.can_record_confidential_notes !== false ? (
                      <div>
                        <label className="flex items-center gap-1.5 text-xs font-semibold text-indigo-900 mb-1">
                          <Lock className="w-3.5 h-3.5" />
                          <span>Confidential Staff Notes (Strictly Private — Never Visible to Students or Other Staff)</span>
                        </label>
                        <textarea
                          rows={3}
                          value={confidentialNotes}
                          onChange={(e) => setConfidentialNotes(e.target.value)}
                          placeholder="Private professional notes — strictly hidden from students, welfare officers, and admins."
                          className="w-full rounded-xl border border-indigo-200 bg-indigo-50/40 px-3 py-2 text-xs"
                        />
                      </div>
                    ) : (
                      <div className="p-3 rounded-xl bg-slate-100 border border-slate-200 text-xs text-slate-600">
                        Confidential clinical notes are disabled for {formatRoleLabel(user?.role)}.
                      </div>
                    )}
                    <button
                      type="submit"
                      className="px-5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                    >
                      Save Session Completion
                    </button>
                  </form>
                )}

                {/* Offer Follow-Up */}
                {["SUPPORT_COMPLETED", "FOLLOW_UP_REQUIRED", "CLOSED"].includes(selected.status) && (
                  <form
                    onSubmit={handleOfferFollowUp}
                    className="p-4 rounded-2xl bg-purple-50/60 border border-purple-200 space-y-2"
                  >
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-purple-900">
                      <RotateCcw className="w-3.5 h-3.5" />
                      <span>Offer Follow-Up Check-In</span>
                    </div>
                    <div className="flex flex-col sm:flex-row gap-2">
                      <input
                        type="text"
                        required
                        value={followUpReason}
                        onChange={(e) => setFollowUpReason(e.target.value)}
                        placeholder="Reason or topic for follow-up meeting..."
                        className="flex-1 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs"
                      />
                      <button
                        type="submit"
                        className="px-4 py-2 rounded-xl bg-purple-600 hover:bg-purple-700 text-white text-xs font-semibold shrink-0"
                      >
                        Offer Follow-Up
                      </button>
                    </div>
                  </form>
                )}

                {/* Existing Sessions */}
                {selected.sessions.length > 0 && (
                  <div className="space-y-2">
                    <h3 className="text-sm font-semibold text-slate-900">Recorded Sessions</h3>
                    {selected.sessions.map((s) => (
                      <div key={s.id} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-1.5">
                        <div className="font-semibold text-slate-800">
                          Attendance: {s.attendance_status} • Support Delivered:{" "}
                          {s.support_delivered ? "Yes" : "No"}
                        </div>
                        {s.session_summary_for_student && (
                          <div className="text-slate-700">
                            <strong>Student-Visible Summary:</strong> {s.session_summary_for_student}
                          </div>
                        )}
                        {s.confidential_notes && (
                          <div className="p-2.5 rounded-lg bg-indigo-50 border border-indigo-200 text-indigo-950 flex items-start gap-2">
                            <Lock className="w-3.5 h-3.5 text-indigo-700 shrink-0 mt-0.5" />
                            <div>
                              <strong>Confidential Staff Notes (Private):</strong>{" "}
                              {s.confidential_notes}
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="bg-white rounded-2xl border border-slate-200 p-6">
                <h3 className="text-base font-semibold text-slate-900 mb-3">
                  Support Request History
                </h3>
                <ReferralTimeline history={selected.history} showInternalNotes />
              </div>
            </div>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={closeConfirmOpen}
        title="Close Support Request?"
        description="This marks the support request as closed. The student can still request a follow-up or submit a new support request later."
        confirmLabel="Close Support Request"
        onConfirm={handleCloseSupportRequest}
        onCancel={() => setCloseConfirmOpen(false)}
      />
    </DashboardLayout>
  );
};
