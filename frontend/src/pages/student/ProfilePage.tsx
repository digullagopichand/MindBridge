import React, { useEffect, useState } from "react";
import { Shield, Trash2 } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { useToast } from "../../contexts/ToastContext";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { formatLocalDateTime } from "../../utils/date";

export const ProfilePage: React.FC = () => {
  const { showToast } = useToast();
  const [data, setData] = useState<any>(null);
  const [department, setDepartment] = useState("");
  const [yearOfStudy, setYearOfStudy] = useState("");
  const [preferredMode, setPreferredMode] = useState("IN_PERSON");
  const [retentionConsent, setRetentionConsent] = useState(true);
  const [deleteConfirm, setDeleteConfirm] = useState(false);

  const load = () => {
    api.get("/api/student/profile").then((res) => {
      setData(res.data);
      setDepartment(res.data.profile.department || "");
      setYearOfStudy(res.data.profile.year_of_study || "");
      setPreferredMode(res.data.profile.preferred_contact_mode || "IN_PERSON");
      setRetentionConsent(Boolean(res.data.profile.data_retention_consent));
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.patch("/api/student/profile", {
      department,
      year_of_study: yearOfStudy,
      preferred_contact_mode: preferredMode,
      data_retention_consent: retentionConsent,
    });
    showToast("Profile and privacy settings saved", "success");
    load();
  };

  const handleDeleteData = async () => {
    setDeleteConfirm(false);
    const res = await api.post("/api/student/privacy/request-deletion");
    showToast(res.data.message, "info");
    load();
  };

  if (!data) {
    return (
      <DashboardLayout>
        <div className="text-sm text-slate-500">Loading profile...</div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="max-w-3xl space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Profile & Privacy Settings</h1>
          <p className="text-sm text-slate-600">
            Manage your contact preferences, review consent logs, and control data retention.
          </p>
        </div>

        <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name</label>
              <input
                type="text"
                disabled
                value={data.user.full_name}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-600"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Email</label>
              <input
                type="text"
                disabled
                value={data.user.email}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-600"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Department</label>
              <input
                type="text"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-600 mb-1">Year of Study</label>
              <input
                type="text"
                value={yearOfStudy}
                onChange={(e) => setYearOfStudy(e.target.value)}
                className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">
              Preferred Appointment Mode
            </label>
            <select
              value={preferredMode}
              onChange={(e) => setPreferredMode(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="IN_PERSON">In-person</option>
              <option value="ONLINE">Online</option>
            </select>
          </div>

          <label className="flex items-start gap-3 p-3 rounded-xl bg-slate-50 border border-slate-200">
            <input
              type="checkbox"
              checked={retentionConsent}
              onChange={(e) => setRetentionConsent(e.target.checked)}
              className="mt-1"
            />
            <span className="text-xs text-slate-700">
              I consent to institutional retention of my support request history for{" "}
              {data.privacy_policy.data_retention_days} days per university wellbeing policy.
            </span>
          </label>

          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
          >
            Save Preferences
          </button>
        </form>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-slate-900">
            <Shield className="w-5 h-5 text-teal-600" />
            <span>University Privacy & Data Retention Policy</span>
          </div>
          <p className="text-sm text-slate-600">{data.privacy_policy.policy_text}</p>
          <div className="pt-2">
            <button
              type="button"
              onClick={() => setDeleteConfirm(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-rose-200 text-rose-700 text-xs font-semibold hover:bg-rose-50"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Clear Chat History & Request Data Deletion</span>
            </button>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
          <h2 className="font-semibold text-slate-900 text-sm">Your Consent History</h2>
          {data.consent_records.length === 0 ? (
            <p className="text-xs text-slate-500">No consent events recorded yet.</p>
          ) : (
            <div className="divide-y divide-slate-100 text-xs">
              {data.consent_records.map((c: any) => (
                <div key={c.id} className="py-2 flex items-center justify-between gap-2">
                  <div>
                    <span className="font-semibold text-slate-800">{c.consent_type}</span>
                    <div className="text-slate-500">{c.scope_description}</div>
                  </div>
                  <span className="text-slate-500 shrink-0">
                    {formatLocalDateTime(c.consented_at)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={deleteConfirm}
        title="Clear chat history and request deletion?"
        description="This immediately removes your stored chatbot conversations and logs a formal data deletion request for institutional review."
        confirmLabel="Proceed"
        danger
        onConfirm={handleDeleteData}
        onCancel={() => setDeleteConfirm(false)}
      />
    </DashboardLayout>
  );
};
