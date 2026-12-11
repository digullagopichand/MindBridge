import React, { useEffect, useState } from "react";
import { CalendarPlus, Trash2 } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { AvailabilitySlot } from "../../types";
import { formatLocalTimeRange } from "../../utils/date";
import { useToast } from "../../contexts/ToastContext";

export const AvailabilityPage: React.FC = () => {
  const { showToast } = useToast();
  const [slots, setSlots] = useState<AvailabilitySlot[]>([]);
  const [dateStr, setDateStr] = useState(() => {
    const d = new Date(Date.now() + 86400000);
    return d.toISOString().slice(0, 10);
  });
  const [startTime, setStartTime] = useState("10:00");
  const [durationMins, setDurationMins] = useState(45);
  const [mode, setMode] = useState("BOTH");
  const [locationOrLink, setLocationOrLink] = useState("Wellbeing Room 102 / Video Link");

  const load = () => {
    api.get<AvailabilitySlot[]>("/api/appointments/availability").then((res) => setSlots(res.data));
  };

  useEffect(() => {
    load();
  }, []);

  const handlePublish = async (e: React.FormEvent) => {
    e.preventDefault();
    const start = new Date(`${dateStr}T${startTime}:00`);
    const end = new Date(start.getTime() + durationMins * 60000);
    try {
      await api.post("/api/appointments/availability", {
        start_time: start.toISOString(),
        end_time: end.toISOString(),
        mode,
        location_or_link: locationOrLink,
      });
      showToast("Availability slot published", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not create slot", "error");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/api/appointments/availability/${id}`);
      showToast("Slot removed", "info");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Cannot delete booked slot", "error");
    }
  };

  return (
    <DashboardLayout>
      <div className="max-w-4xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Availability Calendar</h1>
          <p className="text-sm text-slate-600">
            Publish actual available appointment slots. Students can only book published, unbooked slots.
          </p>
        </div>

        <form onSubmit={handlePublish} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-slate-900 text-sm">
            <CalendarPlus className="w-4 h-4 text-teal-600" />
            <span>Publish New Slot</span>
          </div>
          <div className="grid sm:grid-cols-4 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Date</label>
              <input
                type="date"
                required
                value={dateStr}
                onChange={(e) => setDateStr(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Start Time</label>
              <input
                type="time"
                required
                value={startTime}
                onChange={(e) => setStartTime(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Duration (mins)</label>
              <select
                value={durationMins}
                onChange={(e) => setDurationMins(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                <option value={30}>30 mins</option>
                <option value={45}>45 mins</option>
                <option value={60}>60 mins</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Mode</label>
              <select
                value={mode}
                onChange={(e) => setMode(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                <option value="BOTH">Both Online & In-person</option>
                <option value="ONLINE">Online only</option>
                <option value="IN_PERSON">In-person only</option>
              </select>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              value={locationOrLink}
              onChange={(e) => setLocationOrLink(e.target.value)}
              placeholder="Room number or secure video link instructions"
              className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2 text-sm"
            />
            <button
              type="submit"
              className="px-5 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold"
            >
              Publish Slot
            </button>
          </div>
        </form>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
          <h2 className="font-semibold text-slate-900">Published Slots ({slots.length})</h2>
          {slots.length === 0 ? (
            <p className="text-sm text-slate-500">No slots published yet.</p>
          ) : (
            <div className="divide-y divide-slate-100">
              {slots.map((s) => (
                <div key={s.id} className="py-3 flex items-center justify-between gap-3">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">
                      {formatLocalTimeRange(s.start_time, s.end_time)}
                    </div>
                    <div className="text-xs text-slate-500">
                      {s.mode} • {s.location_or_link}
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <span
                      className={`text-xs font-semibold px-2.5 py-0.5 rounded-full ${
                        s.is_booked
                          ? "bg-amber-100 text-amber-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {s.is_booked ? "Booked" : "Available"}
                    </span>
                    {!s.is_booked && (
                      <button
                        onClick={() => handleDelete(s.id)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                        aria-label="Remove slot"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
};
