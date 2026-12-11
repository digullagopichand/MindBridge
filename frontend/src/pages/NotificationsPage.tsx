import React, { useEffect, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { DashboardLayout } from "../layouts/DashboardLayout";
import api from "../services/api";
import { NotificationItem } from "../types";
import { formatLocalDateTime } from "../utils/date";
import { useToast } from "../contexts/ToastContext";

export const NotificationsPage: React.FC = () => {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const { showToast } = useToast();

  const load = () => {
    api
      .get<NotificationItem[]>("/api/notifications")
      .then((res) => setItems(res.data))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: number) => {
    await api.post(`/api/notifications/${id}/read`);
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const markAllRead = async () => {
    await api.post("/api/notifications/read-all");
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
    showToast("All notifications marked as read", "success");
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Notifications</h1>
            <p className="text-sm text-slate-600">Updates on support requests, appointments, and follow-ups.</p>
          </div>
          {items.some((i) => !i.is_read) && (
            <button
              onClick={markAllRead}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-white border border-slate-300 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              <CheckCheck className="w-4 h-4 text-teal-600" />
              <span>Mark all read</span>
            </button>
          )}
        </div>

        {loading ? (
          <div className="text-slate-500 text-sm py-8">Loading notifications...</div>
        ) : items.length === 0 ? (
          <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center">
            <Bell className="w-8 h-8 text-slate-300 mx-auto mb-2" />
            <p className="text-sm font-medium text-slate-700">No notifications yet</p>
            <p className="text-xs text-slate-500 mt-1">
              You will see support request updates, provider acceptances, and appointment confirmations here.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((n) => (
              <div
                key={n.id}
                className={`rounded-2xl border p-4 flex items-start justify-between gap-4 ${
                  n.is_read
                    ? "bg-white border-slate-200"
                    : n.notification_type === "SAFETY_ALERT"
                    ? "bg-rose-50 border-rose-300"
                    : "bg-sky-50/70 border-sky-200"
                }`}
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-slate-900">{n.title}</span>
                    {!n.is_read && (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-teal-600 text-white">
                        NEW
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-slate-700 mt-1">{n.message}</p>
                  <div className="text-xs text-slate-500 mt-2">{formatLocalDateTime(n.created_at)}</div>
                </div>
                {!n.is_read && (
                  <button
                    onClick={() => markRead(n.id)}
                    className="text-xs font-medium text-sky-700 hover:underline shrink-0"
                  >
                    Mark read
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
