import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Calendar,
  CheckCircle2,
  ClipboardList,
  Clock,
  FileCheck2,
  History,
  PlayCircle,
  RotateCcw,
  Users,
} from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import { useAuth } from "../../contexts/AuthContext";
import api from "../../services/api";
import { Appointment, AvailabilitySlot, FollowUp, Referral } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { formatLocalDateTime, formatLocalTimeRange } from "../../utils/date";
import { formatRoleLabel } from "../../utils/roles";
import { useToast } from "../../contexts/ToastContext";

export const CounsellorDashboard: React.FC = () => {
  const { user, staffVerificationStatus, departmentName, permissions } = useAuth();
  const { showToast } = useToast();
  const [referrals, setReferrals] = useState<Referral[]>([]);
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [slots, setSlots] = useState<AvailabilitySlot[]>([]);
  const [followUps, setFollowUps] = useState<FollowUp[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      const [r, a, s, f] = await Promise.all([
        api.get<Referral[]>("/api/referrals"),
        api.get<Appointment[]>("/api/appointments"),
        api.get<AvailabilitySlot[]>("/api/appointments/availability"),
        api.get<FollowUp[]>("/api/appointments/follow-ups"),
      ]);
      setReferrals(r.data);
      setAppointments(a.data);
      setSlots(s.data);
      setFollowUps(f.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const newRequests = referrals.filter((r) =>
    ["PROVIDER_ASSIGNED", "AWAITING_PROVIDER"].includes(r.status)
  );
  const inProgressRequests = referrals.filter((r) => r.status === "SUPPORT_IN_PROGRESS");
  const upcomingAppts = appointments.filter((a) =>
    ["REQUESTED", "PROVIDER_OFFERED", "CONFIRMED", "RESCHEDULE_REQUESTED", "RESCHEDULED"].includes(
      a.status
    )
  );
  const completedSessions = referrals.flatMap((r) =>
    r.sessions
      .filter((s) => s.support_delivered)
      .map((s) => ({
        ...s,
        student_name: r.student_name,
        request_id: r.id,
      }))
  );
  const openFollowUps = followUps.filter((f) => ["REQUESTED", "SCHEDULED"].includes(f.status));
  const openSlots = slots.filter((s) => !s.is_booked);

  // Deduplicated assigned students list
  const assignedStudentsMap = new Map<
    number,
    { student_user_id: number; student_name: string; student_email?: string | null; latestRequest: Referral }
  >();
  for (const r of referrals) {
    if (!assignedStudentsMap.has(r.student_user_id)) {
      assignedStudentsMap.set(r.student_user_id, {
        student_user_id: r.student_user_id,
        student_name: r.student_name || `Student #${r.student_user_id}`,
        student_email: r.student_email,
        latestRequest: r,
      });
    }
  }
  const assignedStudents = Array.from(assignedStudentsMap.values());

  const handleQuickAcceptRequest = async (reqId: number) => {
    try {
      await api.post(`/api/referrals/${reqId}/respond`, {
        accept: true,
        student_visible_update: "Your support request has been accepted. You can now schedule a meeting.",
      });
      showToast("Support request accepted", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not accept request", "error");
    }
  };

  const handleQuickAcceptAppt = async (apptId: number) => {
    try {
      await api.post(`/api/appointments/${apptId}/accept`);
      showToast("Appointment confirmed", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not confirm appointment", "error");
    }
  };

  const handleQuickStartSession = async (reqId: number) => {
    try {
      await api.post(`/api/referrals/${reqId}/status`, {
        new_status: "SUPPORT_IN_PROGRESS",
        student_visible_update: "Your support session is now in progress.",
        internal_note: `Session started by ${formatRoleLabel(user?.role)} from Staff Portal.`,
      });
      showToast("Session started", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not start session", "error");
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              {departmentName || "Department"} Portal — {user?.full_name}
            </h1>
            <p className="text-sm text-slate-600">
              {formatRoleLabel(user?.role)} • Review department requests, schedule meetings, update statuses, and record session outcomes.
            </p>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {staffVerificationStatus && <StatusBadge status={staffVerificationStatus} />}
            {permissions.can_coordinate_routing && (
              <Link
                to="/staff/routing"
                className="px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold"
              >
                Cross-Dept Routing
              </Link>
            )}
            <Link
              to="/staff/availability"
              className="px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
            >
              Manage Availability ({openSlots.length} open)
            </Link>
          </div>
        </div>

        {/* Key Operational Counters */}
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-3">
          {[
            { label: "New Requests", count: newRequests.length, icon: <ClipboardList className="w-4 h-4 text-indigo-600" />, to: "/staff/referrals" },
            { label: "Assigned Students", count: assignedStudents.length, icon: <Users className="w-4 h-4 text-sky-600" />, to: "/staff/referrals" },
            { label: "Upcoming Meetings", count: upcomingAppts.length, icon: <Calendar className="w-4 h-4 text-teal-600" />, to: "/staff/appointments" },
            { label: "In Progress", count: inProgressRequests.length, icon: <PlayCircle className="w-4 h-4 text-blue-600" />, to: "/staff/referrals" },
            { label: "Completed Sessions", count: completedSessions.length, icon: <FileCheck2 className="w-4 h-4 text-emerald-600" />, to: "/staff/referrals" },
            { label: "Follow-Ups", count: openFollowUps.length, icon: <RotateCcw className="w-4 h-4 text-purple-600" />, to: "/staff/follow-ups" },
          ].map((stat) => (
            <Link
              key={stat.label}
              to={stat.to}
              className="bg-white rounded-2xl border border-slate-200 p-4 hover:border-sky-300 transition-colors"
            >
              <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                {stat.icon}
                <span className="truncate">{stat.label}</span>
              </div>
              <div className="text-2xl font-bold text-slate-900 mt-1.5">{stat.count}</div>
            </Link>
          ))}
        </div>

        {/* Row 1: New Support Requests + Sessions In Progress */}
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                <ClipboardList className="w-4 h-4 text-indigo-600" />
                <span>New Support Requests ({newRequests.length})</span>
              </h2>
              <Link to="/staff/referrals" className="text-xs font-semibold text-sky-700 hover:underline">
                View all
              </Link>
            </div>
            {loading ? (
              <p className="text-xs text-slate-500">Loading...</p>
            ) : newRequests.length === 0 ? (
              <p className="text-xs text-slate-500 bg-slate-50 rounded-xl p-4">
                No new requests waiting for acceptance.
              </p>
            ) : (
              <div className="divide-y divide-slate-100">
                {newRequests.map((r) => (
                  <div key={r.id} className="py-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="text-sm font-semibold text-slate-900">
                          Request #{r.id} — {r.student_name}
                        </span>
                        {r.is_safety_escalated && <StatusBadge status="URGENT" />}
                      </div>
                      <p className="text-xs text-slate-500 truncate max-w-sm mt-0.5">
                        {r.concern_summary}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleQuickAcceptRequest(r.id)}
                        className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        <span>Accept Request</span>
                      </button>
                      <Link
                        to={`/staff/referrals/${r.id}`}
                        className="px-3 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold"
                      >
                        View
                      </Link>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                <PlayCircle className="w-4 h-4 text-blue-600" />
                <span>Sessions in Progress ({inProgressRequests.length})</span>
              </h2>
              <Link to="/staff/referrals" className="text-xs font-semibold text-sky-700 hover:underline">
                Open workspace
              </Link>
            </div>
            {inProgressRequests.length === 0 ? (
              <p className="text-xs text-slate-500 bg-slate-50 rounded-xl p-4">
                No sessions currently marked in progress. Start a session from an upcoming appointment or support request.
              </p>
            ) : (
              <div className="divide-y divide-slate-100">
                {inProgressRequests.map((r) => (
                  <div key={r.id} className="py-3 flex items-center justify-between gap-2">
                    <div>
                      <div className="text-sm font-semibold text-slate-900">
                        Request #{r.id} — {r.student_name}
                      </div>
                      <div className="text-xs text-slate-500">
                        {r.triage_primary_label || r.category_name}
                      </div>
                    </div>
                    <Link
                      to={`/staff/referrals/${r.id}`}
                      className="px-3 py-1.5 rounded-lg bg-sky-600 text-white text-xs font-semibold"
                    >
                      Record Completion
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Row 2: Upcoming Appointments + Follow-Up Requests */}
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                <Calendar className="w-4 h-4 text-teal-600" />
                <span>Upcoming Appointments ({upcomingAppts.length})</span>
              </h2>
              <Link to="/staff/appointments" className="text-xs font-semibold text-teal-700 hover:underline">
                Manage all
              </Link>
            </div>
            {upcomingAppts.length === 0 ? (
              <p className="text-xs text-slate-500 bg-slate-50 rounded-xl p-4">
                No upcoming appointments scheduled.
              </p>
            ) : (
              <div className="divide-y divide-slate-100">
                {upcomingAppts.slice(0, 5).map((a) => {
                  const linkedReq = referrals.find((r) => r.id === a.referral_id);
                  return (
                    <div key={a.id} className="py-3 flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold text-slate-900">
                            {a.student_name || `Student #${a.student_user_id}`}
                          </span>
                          <StatusBadge status={a.status} />
                        </div>
                        <div className="text-xs text-slate-500 mt-0.5">
                          {formatLocalTimeRange(a.scheduled_start, a.scheduled_end)} • {a.mode}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        {["REQUESTED", "RESCHEDULE_REQUESTED"].includes(a.status) && (
                          <button
                            onClick={() => handleQuickAcceptAppt(a.id)}
                            className="px-3 py-1.5 rounded-lg bg-teal-600 text-white text-xs font-semibold"
                          >
                            Confirm
                          </button>
                        )}
                        {a.status === "CONFIRMED" && linkedReq?.status === "APPOINTMENT_SCHEDULED" && (
                          <button
                            onClick={() => handleQuickStartSession(a.referral_id)}
                            className="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-semibold"
                          >
                            Start Session
                          </button>
                        )}
                        <Link
                          to={`/staff/referrals/${a.referral_id}`}
                          className="text-xs font-semibold text-sky-700 hover:underline"
                        >
                          View Request
                        </Link>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                <Clock className="w-4 h-4 text-purple-600" />
                <span>Follow-Up Requests ({openFollowUps.length})</span>
              </h2>
              <Link to="/staff/follow-ups" className="text-xs font-semibold text-purple-700 hover:underline">
                View all ({followUps.length})
              </Link>
            </div>
            {openFollowUps.length === 0 ? (
              <p className="text-xs text-slate-500 bg-slate-50 rounded-xl p-4">
                No pending follow-up requests.
              </p>
            ) : (
              <div className="divide-y divide-slate-100">
                {openFollowUps.slice(0, 5).map((f) => (
                  <div key={f.id} className="py-3 flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-slate-900">
                          Request #{f.referral_id}
                        </span>
                        <StatusBadge status={f.status} />
                      </div>
                      <p className="text-xs text-slate-600 truncate max-w-xs mt-0.5">{f.reason}</p>
                    </div>
                    <Link
                      to={`/staff/referrals/${f.referral_id}`}
                      className="px-3 py-1.5 rounded-lg bg-sky-50 text-sky-800 text-xs font-semibold hover:bg-sky-100 shrink-0"
                    >
                      Schedule Meeting
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Row 3: Assigned Students + Completed Sessions + Support Request History */}
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2">
              <Users className="w-4 h-4 text-sky-600" />
              <span>Assigned Students ({assignedStudents.length})</span>
            </h2>
            {assignedStudents.length === 0 ? (
              <p className="text-xs text-slate-500">No assigned students yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {assignedStudents.slice(0, 6).map((s) => (
                  <div key={s.student_user_id} className="py-2.5 flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-slate-900 truncate">
                        {s.student_name}
                      </div>
                      <div className="text-[11px] text-slate-500 truncate">
                        Latest: Request #{s.latestRequest.id}
                      </div>
                    </div>
                    <Link
                      to={`/staff/referrals/${s.latestRequest.id}`}
                      className="text-xs font-semibold text-sky-700 hover:underline shrink-0"
                    >
                      View
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2">
              <FileCheck2 className="w-4 h-4 text-emerald-600" />
              <span>Completed Sessions ({completedSessions.length})</span>
            </h2>
            {completedSessions.length === 0 ? (
              <p className="text-xs text-slate-500">No completed sessions recorded yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {completedSessions.slice(0, 5).map((s) => (
                  <div key={s.id} className="py-2.5 flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-slate-900 truncate">
                        {s.student_name || `Request #${s.request_id}`}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        {formatLocalDateTime(s.session_completed_at || s.created_at)}
                      </div>
                    </div>
                    <Link
                      to={`/staff/referrals/${s.request_id}`}
                      className="text-xs font-semibold text-emerald-700 hover:underline shrink-0"
                    >
                      Notes
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-slate-900 flex items-center gap-2">
                <History className="w-4 h-4 text-slate-600" />
                <span>Support Request History</span>
              </h2>
              <Link to="/staff/referrals" className="text-xs font-semibold text-sky-700 hover:underline inline-flex items-center gap-1">
                <span>All</span>
                <ArrowRight className="w-3 h-3" />
              </Link>
            </div>
            {referrals.length === 0 ? (
              <p className="text-xs text-slate-500">No support requests assigned yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {referrals.slice(0, 6).map((r) => (
                  <div key={r.id} className="py-2.5 flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <span className="text-xs font-semibold text-slate-900">
                          #{r.id} {r.student_name}
                        </span>
                      </div>
                      <div className="mt-1">
                        <StatusBadge status={r.status} />
                      </div>
                    </div>
                    <Link
                      to={`/staff/referrals/${r.id}`}
                      className="text-xs font-semibold text-sky-700 hover:underline shrink-0"
                    >
                      View Support Request
                    </Link>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
