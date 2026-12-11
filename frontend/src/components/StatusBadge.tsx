import React from "react";
import { formatStatusLabel } from "../utils/date";

const STATUS_STYLES: Record<string, string> = {
  SUBMITTED: "bg-slate-100 text-slate-700 border-slate-200",
  TRIAGE_COMPLETED: "bg-sky-100 text-sky-800 border-sky-200",
  AWAITING_PROVIDER: "bg-amber-100 text-amber-800 border-amber-200",
  PROVIDER_ASSIGNED: "bg-indigo-100 text-indigo-800 border-indigo-200",
  ACCEPTED: "bg-cyan-100 text-cyan-800 border-cyan-200",
  APPOINTMENT_PENDING: "bg-amber-100 text-amber-800 border-amber-200",
  APPOINTMENT_SCHEDULED: "bg-teal-100 text-teal-800 border-teal-200",
  SUPPORT_IN_PROGRESS: "bg-blue-100 text-blue-800 border-blue-200",
  SUPPORT_COMPLETED: "bg-emerald-100 text-emerald-800 border-emerald-200",
  FOLLOW_UP_REQUIRED: "bg-purple-100 text-purple-800 border-purple-200",
  FOLLOW_UP_SCHEDULED: "bg-teal-100 text-teal-800 border-teal-200",
  CLOSED: "bg-slate-200 text-slate-800 border-slate-300",
  DECLINED: "bg-rose-100 text-rose-800 border-rose-200",
  CANCELLED: "bg-slate-100 text-slate-500 border-slate-200",
  REASSIGNMENT_REQUIRED: "bg-orange-100 text-orange-800 border-orange-200",
  CONFIRMED: "bg-emerald-100 text-emerald-800 border-emerald-200",
  REQUESTED: "bg-amber-100 text-amber-800 border-amber-200",
  PROVIDER_OFFERED: "bg-sky-100 text-sky-800 border-sky-200",
  COMPLETED: "bg-emerald-100 text-emerald-800 border-emerald-200",
  URGENT: "bg-rose-100 text-rose-800 border-rose-300",
  HIGH: "bg-orange-100 text-orange-800 border-orange-200",
  NORMAL: "bg-slate-100 text-slate-700 border-slate-200",
  VERIFIED: "bg-emerald-100 text-emerald-800 border-emerald-200",
  PENDING: "bg-amber-100 text-amber-800 border-amber-200",
  REJECTED: "bg-rose-100 text-rose-800 border-rose-200",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const style = STATUS_STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${style}`}
    >
      {formatStatusLabel(status)}
    </span>
  );
};
