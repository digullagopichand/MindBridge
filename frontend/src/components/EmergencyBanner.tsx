import React from "react";
import { PhoneCall, ShieldAlert } from "lucide-react";
import { EmergencyResource } from "../types";

interface EmergencyBannerProps {
  guidance?: string | null;
  resources?: EmergencyResource[];
}

export const EmergencyBanner: React.FC<EmergencyBannerProps> = ({ guidance, resources }) => {
  const defaultRes: EmergencyResource[] = resources && resources.length > 0
    ? resources
    : [
        {
          label: "Tele-MANAS (National 24x7 Helpline)",
          contact: "14416 / 1800-891-4416",
          note: "Free, confidential immediate human support",
        },
        {
          label: "National Emergency",
          contact: "112",
          note: "Immediate police, fire, or medical response",
        },
      ];

  return (
    <div
      role="alert"
      className="rounded-2xl border-2 border-rose-300 bg-rose-50 p-5 text-rose-950 shadow-sm"
    >
      <div className="flex items-start gap-3">
        <ShieldAlert className="w-6 h-6 text-rose-600 shrink-0 mt-0.5" />
        <div className="flex-1">
          <h3 className="font-semibold text-base text-rose-900">
            Immediate Human Safety & Crisis Support
          </h3>
          <p className="text-sm text-rose-800 mt-1">
            {guidance ||
              "If you are in immediate danger or experiencing an acute crisis, please connect directly with verified human emergency responders right now rather than waiting for a scheduled slot."}
          </p>
          <div className="grid sm:grid-cols-3 gap-3 mt-4">
            {defaultRes.map((r, i) => (
              <div key={i} className="bg-white rounded-xl p-3 border border-rose-200">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-rose-700">
                  <PhoneCall className="w-3.5 h-3.5" />
                  <span>{r.label}</span>
                </div>
                <div className="text-sm font-bold text-slate-900 mt-1">{r.contact}</div>
                <div className="text-xs text-slate-600 mt-0.5">{r.note}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
