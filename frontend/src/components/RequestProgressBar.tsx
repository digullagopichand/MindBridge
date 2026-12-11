import React from "react";
import { CheckCircle2 } from "lucide-react";

const STAGES = [
  { key: "SUBMITTED", label: "Submitted" },
  { key: "ASSIGNED", label: "Assigned" },
  { key: "ACCEPTED", label: "Accepted" },
  { key: "SCHEDULED", label: "Scheduled" },
  { key: "COMPLETED", label: "Completed" },
];

export function getRequestStageIndex(status: string): number {
  switch (status) {
    case "SUBMITTED":
    case "TRIAGE_COMPLETED":
    case "AWAITING_PROVIDER":
    case "REASSIGNMENT_REQUIRED":
    case "DECLINED":
      return 0;
    case "PROVIDER_ASSIGNED":
      return 1;
    case "ACCEPTED":
    case "APPOINTMENT_PENDING":
      return 2;
    case "APPOINTMENT_SCHEDULED":
    case "SUPPORT_IN_PROGRESS":
    case "FOLLOW_UP_SCHEDULED":
      return 3;
    case "SUPPORT_COMPLETED":
    case "FOLLOW_UP_REQUIRED":
    case "CLOSED":
      return 4;
    default:
      return 0;
  }
}

export function getFriendlyStatusMessage(status: string): string {
  switch (status) {
    case "SUBMITTED":
    case "TRIAGE_COMPLETED":
    case "AWAITING_PROVIDER":
      return "Your request is being matched with a campus staff member.";
    case "PROVIDER_ASSIGNED":
      return "A counsellor has received your request and will review it soon.";
    case "ACCEPTED":
      return "Accepted! Pick an available appointment slot below.";
    case "APPOINTMENT_PENDING":
      return "Waiting for appointment confirmation.";
    case "APPOINTMENT_SCHEDULED":
      return "Your meeting is confirmed. Check the date and time below.";
    case "SUPPORT_IN_PROGRESS":
      return "Your support session is underway.";
    case "SUPPORT_COMPLETED":
      return "Session completed. You can request a follow-up anytime.";
    case "FOLLOW_UP_REQUIRED":
      return "A follow-up meeting is recommended. Pick or confirm a time.";
    case "FOLLOW_UP_SCHEDULED":
      return "Your follow-up meeting is confirmed.";
    case "CLOSED":
      return "Support request closed. You can submit a new request anytime.";
    case "CANCELLED":
      return "This support request was cancelled.";
    case "REASSIGNMENT_REQUIRED":
    case "DECLINED":
      return "A coordinator is matching you with another available counsellor.";
    default:
      return "Active support request.";
  }
}

export const RequestProgressBar: React.FC<{ status: string; compact?: boolean }> = ({
  status,
  compact = false,
}) => {
  if (status === "CANCELLED") {
    return (
      <div className="text-xs text-slate-500 bg-slate-100 rounded-lg px-3 py-1.5">
        Request cancelled
      </div>
    );
  }

  const activeIdx = getRequestStageIndex(status);
  const pct = Math.round(((activeIdx + 1) / STAGES.length) * 100);

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-slate-700">{getFriendlyStatusMessage(status)}</span>
        <span className="font-semibold text-teal-700 shrink-0 ml-2">{pct}%</span>
      </div>
      <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden">
        <div
          className="h-full rounded-full bg-gradient-to-r from-sky-600 to-teal-500 transition-all duration-300"
          style={{ width: `${pct}%` }}
        />
      </div>
      {!compact && (
        <div className="grid grid-cols-5 gap-1 pt-1">
          {STAGES.map((stage, idx) => {
            const done = idx <= activeIdx;
            return (
              <div key={stage.key} className="flex items-center gap-1 min-w-0">
                <CheckCircle2
                  className={`w-3.5 h-3.5 shrink-0 ${
                    done ? "text-teal-600" : "text-slate-300"
                  }`}
                />
                <span
                  className={`text-[11px] truncate ${
                    done ? "font-semibold text-slate-800" : "text-slate-400"
                  }`}
                >
                  {stage.label}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
