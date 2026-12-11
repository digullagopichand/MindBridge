import React from "react";
import { CheckCircle2, Circle, Clock } from "lucide-react";
import { ReferralHistoryItem } from "../types";
import { formatLocalDateTime, formatStatusLabel } from "../utils/date";

interface ReferralTimelineProps {
  history: ReferralHistoryItem[];
  showInternalNotes?: boolean;
}

export const ReferralTimeline: React.FC<ReferralTimelineProps> = ({
  history,
  showInternalNotes = false,
}) => {
  if (!history || history.length === 0) {
    return (
      <div className="text-sm text-slate-500 py-4 flex items-center gap-2">
        <Clock className="w-4 h-4" />
        <span>No timeline transitions recorded yet.</span>
      </div>
    );
  }

  return (
    <ol className="relative border-l-2 border-sky-200 ml-3 space-y-5 my-2">
      {history.map((item, idx) => {
        const isLast = idx === history.length - 1;
        return (
          <li key={item.id} className="ml-6 relative">
            <span
              className={`absolute -left-[33px] top-0.5 flex items-center justify-center w-6 h-6 rounded-full ring-4 ring-white ${
                isLast ? "bg-teal-600 text-white" : "bg-sky-100 text-sky-700"
              }`}
            >
              {isLast ? <CheckCircle2 className="w-3.5 h-3.5" /> : <Circle className="w-3 h-3" />}
            </span>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-sm font-semibold text-slate-900">
                {formatStatusLabel(item.new_status)}
              </span>
              <span className="text-xs text-slate-500">
                {formatLocalDateTime(item.created_at)}
              </span>
            </div>
            <div className="text-xs text-slate-500 mt-0.5">
              Updated by {item.actor_role.replace(/_/g, " ")}
            </div>
            {item.student_visible_update && (
              <p className="text-sm text-slate-700 mt-1.5 bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">
                {item.student_visible_update}
              </p>
            )}
            {showInternalNotes && item.internal_note && (
              <p className="text-xs text-indigo-800 mt-1.5 bg-indigo-50 border border-indigo-200 rounded-lg px-3 py-1.5">
                Staff note: {item.internal_note}
              </p>
            )}
          </li>
        );
      })}
    </ol>
  );
};
