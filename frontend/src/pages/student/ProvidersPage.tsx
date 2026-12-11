import React, { useEffect, useState } from "react";
import { Calendar, MapPin, Search, UserCheck } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { AvailabilitySlot, SupportProvider } from "../../types";
import { formatLocalTimeRange } from "../../utils/date";

export const ProvidersPage: React.FC = () => {
  const [providers, setProviders] = useState<SupportProvider[]>([]);
  const [search, setSearch] = useState("");
  const [slotsByProvider, setSlotsByProvider] = useState<Record<number, AvailabilitySlot[]>>({});
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get<SupportProvider[]>("/api/directory/providers")
      .then((res) => setProviders(res.data))
      .finally(() => setLoading(false));
  }, []);

  const toggleSlots = async (providerId: number) => {
    if (expandedId === providerId) {
      setExpandedId(null);
      return;
    }
    setExpandedId(providerId);
    if (!slotsByProvider[providerId]) {
      const { data } = await api.get<AvailabilitySlot[]>(`/api/directory/providers/${providerId}/slots`);
      setSlotsByProvider((prev) => ({ ...prev, [providerId]: data }));
    }
  };

  const filtered = providers.filter((p) => {
    const q = search.toLowerCase();
    return (
      !q ||
      p.full_name.toLowerCase().includes(q) ||
      p.designation.toLowerCase().includes(q) ||
      (p.primary_category_name || "").toLowerCase().includes(q) ||
      p.specializations.some((s) => s.specialization_label.toLowerCase().includes(q))
    );
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Verified Support Providers</h1>
            <p className="text-sm text-slate-600">
              Only administrator-verified and currently active campus professionals appear here.
            </p>
          </div>
          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, cell, specialization..."
              className="w-full rounded-xl border border-slate-300 bg-white pl-10 pr-3.5 py-2 text-sm"
            />
          </div>
        </div>

        {loading ? (
          <div className="text-sm text-slate-500">Loading verified providers...</div>
        ) : filtered.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center text-sm text-slate-600">
            No verified providers match your filter.
          </div>
        ) : (
          <div className="grid md:grid-cols-2 gap-5">
            {filtered.map((p) => (
              <div key={p.id} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <UserCheck className="w-4 h-4 text-teal-600" />
                      <h2 className="font-semibold text-slate-900">{p.full_name}</h2>
                    </div>
                    <p className="text-xs font-medium text-sky-700 mt-0.5">{p.designation}</p>
                    <p className="text-xs text-slate-500 mt-0.5">
                      {p.primary_category_name} • Languages: {p.languages}
                    </p>
                  </div>
                  {p.is_demo && (
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-100 text-amber-800 border border-amber-200">
                      DEMO ACCOUNT
                    </span>
                  )}
                </div>

                {p.bio && <p className="text-sm text-slate-600">{p.bio}</p>}

                <div className="flex flex-wrap gap-1.5">
                  {p.specializations.map((s) => (
                    <span
                      key={s.id}
                      className="text-xs px-2.5 py-0.5 rounded-full bg-teal-50 text-teal-800 border border-teal-200"
                    >
                      {s.specialization_label}
                    </span>
                  ))}
                </div>

                {p.office_location && (
                  <div className="flex items-center gap-1.5 text-xs text-slate-500">
                    <MapPin className="w-3.5 h-3.5" />
                    <span>{p.office_location}</span>
                  </div>
                )}

                <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
                  <span className="text-xs font-medium text-teal-700">
                    {p.available_slots_count} open slot(s)
                  </span>
                  <button
                    onClick={() => toggleSlots(p.id)}
                    className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-sky-50 hover:bg-sky-100 text-sky-800 text-xs font-semibold"
                  >
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{expandedId === p.id ? "Hide Slots" : "Preview Open Slots"}</span>
                  </button>
                </div>

                {expandedId === p.id && (
                  <div className="bg-slate-50 rounded-xl p-3 border border-slate-200 space-y-2">
                    <div className="text-xs font-semibold text-slate-700">
                      Published Upcoming Availability (your local time)
                    </div>
                    {(slotsByProvider[p.id] || []).length === 0 ? (
                      <p className="text-xs text-slate-500">No unbooked future slots published right now.</p>
                    ) : (
                      <div className="space-y-1.5 max-h-44 overflow-y-auto">
                        {(slotsByProvider[p.id] || []).map((slot) => (
                          <div
                            key={slot.id}
                            className="text-xs bg-white rounded-lg px-3 py-2 border border-slate-200 flex items-center justify-between"
                          >
                            <span className="font-medium text-slate-800">
                              {formatLocalTimeRange(slot.start_time, slot.end_time)}
                            </span>
                            <span className="text-[11px] text-slate-500">{slot.mode}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
