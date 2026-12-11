import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Award,
  BellRing,
  Calendar,
  CheckCircle2,
  ClipboardList,
  Compass,
  Heart,
  RotateCcw,
  Sparkles,
  Target,
} from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import { useAuth } from "../../contexts/AuthContext";
import api from "../../services/api";
import { Appointment, EngagementSummary, FollowUp, Referral } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { RequestProgressBar } from "../../components/RequestProgressBar";
import { EmergencyBanner } from "../../components/EmergencyBanner";
import { formatLocalDateTime, formatLocalTimeRange } from "../../utils/date";
import { useToast } from "../../contexts/ToastContext";
import { extractApiError } from "../../utils/errors";

const MOOD_OPTIONS = [
  { key: "CALM", label: "Calm" },
  { key: "BALANCED", label: "Balanced" },
  { key: "TIRED", label: "Tired" },
  { key: "STRESSED", label: "Stressed" },
  { key: "OVERWHELMED", label: "Overwhelmed" },
];

export const StudentDashboard: React.FC = () => {
  const { user, university } = useAuth();
  const { showToast } = useToast();
  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [engagement, setEngagement] = useState<EngagementSummary | null>(null);
  const [loading, setLoading] = useState(true);

  // Quick follow-up inline state
  const [followUpReason, setFollowUpReason] = useState("");
  const [sendingFollowUp, setSendingFollowUp] = useState(false);

  // Quick daily check-in inline state
  const [savingMood, setSavingMood] = useState(false);

  const loadData = async () => {
    try {
      const [refRes, apptRes, fuRes, engRes] = await Promise.all([
        api.get<Referral[]>("/api/referrals"),
        api.get<Appointment[]>("/api/appointments"),
        api.get<FollowUp[]>("/api/appointments/follow-ups"),
        api.get<EngagementSummary>("/api/engagement/summary"),
      ]);
      setReferrals(refRes.data);
      setAppointments(apptRes.data);
      setFollowUps(fuRes.data);
      setEngagement(engRes.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const currentRequest =
    referrals.find((r) => !["CLOSED", "CANCELLED"].includes(r.status)) || referrals[0] || null;

  const upcomingAppts = appointments.filter((a) =>
    ["REQUESTED", "PROVIDER_OFFERED", "CONFIRMED", "RESCHEDULE_REQUESTED", "RESCHEDULED"].includes(
      a.status
    )
  );
  const pendingFollowUps = followUps.filter((f) => ["REQUESTED", "SCHEDULED"].includes(f.status));
  const earnedBadges = engagement?.badges.filter((b) => b.earned) || [];

  const handleConfirmAppt = async (apptId: number) => {
    try {
      await api.post(`/api/appointments/${apptId}/confirm`);
      showToast("Appointment confirmed!", "success");
      loadData();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not confirm appointment", "error");
    }
  };

  const handleQuickCheckIn = async (mood: string) => {
    setSavingMood(true);
    try {
      await api.post("/api/engagement/check-ins", {
        mood,
        energy_level: engagement?.today_checkin?.energy_level ?? 3,
        stress_level:
          engagement?.today_checkin?.stress_level ??
          (mood === "STRESSED" || mood === "OVERWHELMED" ? 4 : 2),
        note: engagement?.today_checkin?.note || undefined,
      });
      showToast("Daily check-in saved", "success");
      await loadData();
    } catch (err: unknown) {
      showToast(extractApiError(err, "Could not save check-in"), "error");
    } finally {
      setSavingMood(false);
    }
  };

  const handleQuickFollowUp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!currentRequest || !followUpReason.trim()) return;
    setSendingFollowUp(true);
    try {
      await api.post("/api/appointments/follow-ups", {
        referral_id: currentRequest.id,
        reason: followUpReason.trim(),
      });
      setFollowUpReason("");
      showToast("Follow-up request sent", "success");
      loadData();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not request follow-up", "error");
    } finally {
      setSendingFollowUp(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Welcome Banner */}
        <div className="bg-gradient-to-r from-sky-700 to-teal-700 rounded-3xl p-6 sm:p-7 text-white shadow-sm">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-5">
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold">
                Hi, {user?.full_name}
              </h1>
              <p className="text-sky-100 mt-1 text-sm max-w-xl">
                Connect confidentially with {university?.name} support staff or explore optional self-care tools.
              </p>
              <div className="mt-4 flex flex-wrap gap-2.5">
                <Link
                  to="/student/questionnaire"
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white text-sky-800 font-semibold text-sm hover:bg-sky-50"
                >
                  <ClipboardList className="w-4 h-4" />
                  <span>Submit Support Request</span>
                </Link>
                <Link
                  to="/student/chatbot"
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-teal-600/80 hover:bg-teal-600 text-white border border-teal-400/50 font-semibold text-sm"
                >
                  <Compass className="w-4 h-4" />
                  <span>Find Right Support</span>
                </Link>
                <Link
                  to="/student/wellbeing"
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-sky-800/60 hover:bg-sky-800 text-white text-sm font-medium"
                >
                  <Sparkles className="w-4 h-4" />
                  <span>Self-Care & Goals</span>
                </Link>
              </div>
            </div>

            {/* Reward Points Highlight */}
            <Link
              to="/student/rewards"
              className="bg-white/10 hover:bg-white/15 border border-white/20 rounded-2xl p-4 sm:min-w-[220px] transition-colors"
            >
              <div className="flex items-center justify-between text-xs text-sky-100 font-medium">
                <span className="flex items-center gap-1.5">
                  <Award className="w-4 h-4 text-amber-300" />
                  <span>Reward Points</span>
                </span>
                <ArrowRight className="w-3.5 h-3.5" />
              </div>
              <div className="text-3xl font-bold mt-1">{engagement?.total_points ?? 0}</div>
              <div className="text-xs text-sky-100 mt-1">
                {earnedBadges.length} badge{earnedBadges.length === 1 ? "" : "s"} earned • Positive engagement
              </div>
            </Link>
          </div>
        </div>

        {/* Appointment & Follow-Up Reminders */}
        {(upcomingAppts.length > 0 || pendingFollowUps.length > 0) && (
          <div className="grid sm:grid-cols-2 gap-4">
            {upcomingAppts.slice(0, 1).map((a) => (
              <div
                key={a.id}
                className="bg-teal-50 border border-teal-200 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3"
              >
                <div className="flex items-start gap-3">
                  <div className="p-2 rounded-xl bg-white border border-teal-200 text-teal-700 shrink-0">
                    <BellRing className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-xs font-bold uppercase text-teal-800">
                      Appointment Reminder
                    </div>
                    <div className="text-sm font-semibold text-slate-900 mt-0.5">
                      {formatLocalTimeRange(a.scheduled_start, a.scheduled_end)}
                    </div>
                    <div className="text-xs text-slate-600">
                      {a.provider_name || "Counsellor"} • {a.mode}
                    </div>
                  </div>
                </div>
                {["PROVIDER_OFFERED", "RESCHEDULED"].includes(a.status) ? (
                  <button
                    onClick={() => handleConfirmAppt(a.id)}
                    className="px-3.5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                  >
                    Confirm Slot
                  </button>
                ) : (
                  <Link
                    to="/student/appointments"
                    className="text-xs font-semibold text-teal-800 hover:underline"
                  >
                    View details
                  </Link>
                )}
              </div>
            ))}

            {pendingFollowUps.slice(0, 1).map((fu) => (
              <div
                key={fu.id}
                className="bg-sky-50 border border-sky-200 rounded-2xl p-4 flex items-center justify-between gap-3"
              >
                <div className="flex items-start gap-3">
                  <div className="p-2 rounded-xl bg-white border border-sky-200 text-sky-700 shrink-0">
                    <RotateCcw className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-xs font-bold uppercase text-sky-800">
                      Follow-Up Reminder
                    </div>
                    <div className="text-sm font-semibold text-slate-900 mt-0.5">
                      Request #{fu.referral_id}
                    </div>
                    <div className="text-xs text-slate-600 line-clamp-1">{fu.reason}</div>
                  </div>
                </div>
                <Link
                  to={`/student/referrals/${fu.referral_id}`}
                  className="px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold shrink-0"
                >
                  Schedule
                </Link>
              </div>
            ))}
          </div>
        )}

        {/* Current Support Request & Progress + Upcoming Appointments */}
        <div className="grid lg:grid-cols-3 gap-6 items-start">
          {/* Current Support Request Card */}
          <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Activity className="w-4 h-4 text-sky-600" />
                <span>Current Support Request</span>
              </h2>
              <Link to="/student/referrals" className="text-xs font-semibold text-sky-700 hover:underline">
                View all ({referrals.length})
              </Link>
            </div>

            {loading ? (
              <p className="text-sm text-slate-500">Loading your support request...</p>
            ) : !currentRequest ? (
              <div className="text-center py-7 bg-slate-50 rounded-xl border border-dashed border-slate-200">
                <p className="text-sm font-medium text-slate-800">No active support requests</p>
                <p className="text-xs text-slate-500 mt-1">
                  Need guidance or someone to talk to? Submit a quick request anytime.
                </p>
                <Link
                  to="/student/questionnaire"
                  className="mt-3 inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-sky-600 text-white text-xs font-semibold"
                >
                  <span>Submit Support Request</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-bold text-slate-900">
                        Request ID #{currentRequest.id}
                      </span>
                      <StatusBadge status={currentRequest.status} />
                    </div>
                    <p className="text-xs text-slate-600 mt-1">
                      {currentRequest.triage_primary_label || currentRequest.category_name || "Wellbeing Support"} •{" "}
                      {currentRequest.provider_name || "Assigning counsellor"}
                    </p>
                  </div>
                  <Link
                    to={`/student/referrals/${currentRequest.id}`}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
                  >
                    <span>View Support Request</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </Link>
                </div>

                {/* Progress Bar */}
                <div className="bg-slate-50 rounded-xl p-4 border border-slate-200">
                  <RequestProgressBar status={currentRequest.status} />
                </div>

                {/* Follow-Up Option */}
                {["SUPPORT_COMPLETED", "FOLLOW_UP_REQUIRED", "CLOSED"].includes(currentRequest.status) && (
                  <form onSubmit={handleQuickFollowUp} className="flex flex-col sm:flex-row gap-2 pt-1">
                    <input
                      type="text"
                      value={followUpReason}
                      onChange={(e) => setFollowUpReason(e.target.value)}
                      placeholder="Want a follow-up check-in? Write a short note..."
                      className="flex-1 rounded-xl border border-slate-300 px-3 py-2 text-xs"
                    />
                    <button
                      type="submit"
                      disabled={sendingFollowUp || !followUpReason.trim()}
                      className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-semibold shrink-0"
                    >
                      Request Follow-Up
                    </button>
                  </form>
                )}
              </div>
            )}
          </div>

          {/* Upcoming Appointments Card */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Calendar className="w-4 h-4 text-teal-600" />
                <span>Upcoming Meetings</span>
              </h2>
              <Link to="/student/appointments" className="text-xs font-semibold text-teal-700 hover:underline">
                Manage
              </Link>
            </div>

            {upcomingAppts.length === 0 ? (
              <div className="bg-slate-50 rounded-xl p-4 text-xs text-slate-600">
                No upcoming meetings scheduled yet.
              </div>
            ) : (
              <div className="space-y-3">
                {upcomingAppts.slice(0, 3).map((a) => (
                  <div key={a.id} className="p-3 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-slate-900">
                        {formatLocalTimeRange(a.scheduled_start, a.scheduled_end)}
                      </span>
                      <StatusBadge status={a.status} />
                    </div>
                    <div className="text-xs text-slate-600">
                      {a.provider_name || "Counsellor"} • {a.mode}
                    </div>
                    {["PROVIDER_OFFERED", "RESCHEDULED"].includes(a.status) && (
                      <button
                        onClick={() => handleConfirmAppt(a.id)}
                        className="mt-1 inline-flex items-center gap-1 px-3 py-1 rounded-lg bg-teal-600 text-white text-[11px] font-semibold"
                      >
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Confirm Meeting</span>
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Optional Engagement: Daily Check-In + Recent Earned Points + Recent Activity */}
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Optional Daily Check-in */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Heart className="w-4 h-4 text-rose-500" />
                <span>Daily Check-In</span>
              </h2>
              <span className="text-[11px] text-slate-400 font-medium">Optional</span>
            </div>
            <p className="text-xs text-slate-600">
              How are you feeling today? For your own reflection only.
            </p>
            <div className="flex flex-wrap gap-2">
              {MOOD_OPTIONS.map((m) => {
                const selected = engagement?.today_checkin?.mood === m.key;
                return (
                  <button
                    key={m.key}
                    disabled={savingMood}
                    onClick={() => handleQuickCheckIn(m.key)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                      selected
                        ? "bg-sky-600 text-white border-sky-600"
                        : "bg-slate-50 text-slate-700 border-slate-200 hover:bg-sky-50"
                    }`}
                  >
                    {m.label}
                  </button>
                );
              })}
            </div>
            <Link
              to="/student/wellbeing"
              className="inline-flex items-center gap-1 text-xs font-semibold text-sky-700 hover:underline pt-1"
            >
              <Target className="w-3.5 h-3.5" />
              <span>Open Goals & Self-Care Library</span>
            </Link>
          </div>

          {/* Recent Earned Points & Badges */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Award className="w-4 h-4 text-amber-500" />
                <span>Recent Earned Points</span>
              </h2>
              <Link to="/student/rewards" className="text-xs font-semibold text-sky-700 hover:underline">
                Progress & Badges
              </Link>
            </div>
            {!engagement || engagement.recent_transactions.length === 0 ? (
              <div className="bg-slate-50 rounded-xl p-4 text-xs text-slate-600">
                Earn points by attending support sessions, completing follow-ups, weekly goals, or self-care activities.
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {engagement.recent_transactions.slice(0, 4).map((tx) => (
                  <div key={tx.id} className="py-2 flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-slate-800 truncate">{tx.title}</div>
                      <div className="text-[11px] text-slate-500">
                        {formatLocalDateTime(tx.created_at)}
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded-full bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-bold shrink-0">
                      +{tx.points}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Recent Activity History */}
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-indigo-600" />
                <span>Recent Activities</span>
              </h2>
              <Link to="/student/rewards" className="text-xs font-semibold text-sky-700 hover:underline">
                Full history
              </Link>
            </div>
            {!engagement || engagement.activity_history.length === 0 ? (
              <div className="bg-slate-50 rounded-xl p-4 text-xs text-slate-600">
                Your check-ins, goals, self-care exercises, and request updates will appear here.
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {engagement.activity_history.slice(0, 4).map((item, idx) => (
                  <div key={idx} className="py-2 flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-slate-800 truncate">{item.title}</div>
                      <div className="text-[11px] text-slate-500 truncate">{item.detail}</div>
                    </div>
                    {item.points_earned && (
                      <span className="text-[11px] font-bold text-teal-700 shrink-0">
                        +{item.points_earned} pts
                      </span>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <EmergencyBanner guidance={university?.emergency_contact_info} />
      </div>
    </DashboardLayout>
  );
};
