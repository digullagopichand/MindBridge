import React, { useEffect, useState } from "react";
import {
  Copy,
  Edit3,
  KeyRound,
  Power,
  ShieldAlert,
  UserCheck,
  UserPlus,
  X,
} from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { SupportCategory, UserRole } from "../../types";
import { StatusBadge } from "../../components/StatusBadge";
import { useToast } from "../../contexts/ToastContext";
import { STAFF_ROLE_OPTIONS, formatRoleLabel } from "../../utils/roles";

interface StaffRow {
  staff_profile_id: number;
  user_id: number;
  staff_identifier?: string | null;
  full_name: string;
  email: string;
  role: UserRole;
  is_user_active: boolean;
  must_change_password?: boolean;
  designation: string;
  department_id?: number | null;
  department_name?: string | null;
  office_location?: string | null;
  verification_status: string;
  is_demo: boolean;
  provider?: {
    id: number;
    is_active: boolean;
    is_verified: boolean;
    accepting_referrals: boolean;
  } | null;
}

interface OneTimeCredential {
  actionLabel: string;
  email: string;
  role: string;
  departmentName?: string | null;
  temporaryPassword: string;
}

export const AdminProvidersPage: React.FC = () => {
  const { showToast } = useToast();
  const [staff, setStaff] = useState<StaffRow[]>([]);
  const [categories, setCategories] = useState<SupportCategory[]>([]);
  const [deptFilter, setDeptFilter] = useState<string>("ALL");

  // Create form
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [autoGeneratePassword, setAutoGeneratePassword] = useState(true);
  const [manualPassword, setManualPassword] = useState("");
  const [role, setRole] = useState<string>("COUNSELLOR");
  const [departmentId, setDepartmentId] = useState<number | "">("");
  const [designation, setDesignation] = useState("");
  const [officeLocation, setOfficeLocation] = useState("");
  const [autoVerify, setAutoVerify] = useState(true);

  // One-time credential banner (shown only once after create or reset)
  const [oneTimeCred, setOneTimeCred] = useState<OneTimeCredential | null>(null);

  // Edit state
  const [editing, setEditing] = useState<StaffRow | null>(null);
  const [editFullName, setEditFullName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editRole, setEditRole] = useState("");
  const [editDepartmentId, setEditDepartmentId] = useState<number | "">("");
  const [editDesignation, setEditDesignation] = useState("");
  const [editOfficeLocation, setEditOfficeLocation] = useState("");
  const [editVerificationStatus, setEditVerificationStatus] = useState("VERIFIED");

  const load = () => {
    Promise.all([
      api.get<StaffRow[]>("/api/admin/staff"),
      api.get<SupportCategory[]>("/api/directory/categories"),
    ]).then(([sRes, cRes]) => {
      setStaff(sRes.data);
      setCategories(cRes.data);
      if (cRes.data.length > 0 && !departmentId) {
        setDepartmentId(cRes.data[0].id);
      }
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleRoleChange = (nextRole: string) => {
    setRole(nextRole);
    const matchedOption = STAFF_ROLE_OPTIONS.find((opt) => opt.role === nextRole);
    if (matchedOption) {
      const matchedCat = categories.find((c) => c.slug === matchedOption.departmentSlug);
      if (matchedCat) setDepartmentId(matchedCat.id);
    }
  };

  const handleDepartmentChange = (nextCatId: number) => {
    setDepartmentId(nextCatId);
    const cat = categories.find((c) => c.id === nextCatId);
    if (cat && role !== "ADMIN") {
      const matchedOption = STAFF_ROLE_OPTIONS.find((opt) => opt.departmentSlug === cat.slug);
      if (matchedOption) setRole(matchedOption.role);
    }
  };

  const handleCreateStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const { data } = await api.post("/api/admin/staff", {
        full_name: fullName,
        email,
        password: autoGeneratePassword ? undefined : manualPassword,
        role,
        department_id: role === "ADMIN" ? undefined : Number(departmentId) || undefined,
        primary_category_id: role === "ADMIN" ? undefined : Number(departmentId) || undefined,
        designation,
        office_location: officeLocation || undefined,
        auto_verify: autoVerify,
        require_password_change: true,
      });

      setOneTimeCred({
        actionLabel: "New Staff Account Created",
        email: data.email,
        role: data.role,
        departmentName: data.department_name,
        temporaryPassword: data.temporary_password,
      });

      setFullName("");
      setEmail("");
      setManualPassword("");
      setDesignation("");
      setOfficeLocation("");
      showToast("Staff account created with temporary password", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not create staff", "error");
    }
  };

  const startEdit = (row: StaffRow) => {
    setEditing(row);
    setEditFullName(row.full_name);
    setEditEmail(row.email);
    setEditRole(row.role);
    setEditDepartmentId(row.department_id || "");
    setEditDesignation(row.designation);
    setEditOfficeLocation(row.office_location || "");
    setEditVerificationStatus(row.verification_status);
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    try {
      await api.patch(`/api/admin/staff/${editing.staff_profile_id}`, {
        full_name: editFullName,
        email: editEmail,
        role: editRole,
        department_id: editRole === "ADMIN" ? undefined : Number(editDepartmentId) || undefined,
        designation: editDesignation,
        office_location: editOfficeLocation || undefined,
        verification_status: editVerificationStatus,
      });
      showToast("Staff account updated", "success");
      setEditing(null);
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not update staff account", "error");
    }
  };

  const handleToggleActive = async (row: StaffRow) => {
    try {
      await api.post(`/api/admin/staff/${row.staff_profile_id}/status`, {
        is_active: !row.is_user_active,
      });
      showToast(
        row.is_user_active ? "Staff account deactivated" : "Staff account reactivated",
        "info"
      );
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not update account status", "error");
    }
  };

  const handleResetPassword = async (row: StaffRow) => {
    try {
      const { data } = await api.post(`/api/admin/staff/${row.staff_profile_id}/reset-password`, {});
      setOneTimeCred({
        actionLabel: "Temporary Password Reset",
        email: data.email,
        role: data.role,
        departmentName: row.department_name,
        temporaryPassword: data.temporary_password,
      });
      showToast("Temporary password reset. User must change it on next login.", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not reset password", "error");
    }
  };

  const handleVerify = async (staffProfileId: number, status: string) => {
    try {
      await api.post(`/api/admin/staff/${staffProfileId}/verify`, { status });
      showToast(`Staff verification updated to ${status}`, "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Verification update failed", "error");
    }
  };

  const filteredStaff = staff.filter((s) => {
    if (deptFilter === "ALL") return true;
    return String(s.department_id || "") === deptFilter;
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">
            Department Staff &amp; Account Management
          </h1>
          <p className="text-sm text-slate-600">
            Create, edit, verify, deactivate, assign departments, and issue one-time temporary
            passwords for staff across all 11 departments.
          </p>
        </div>

        {/* One-time generated credentials display */}
        {oneTimeCred && (
          <div className="bg-amber-50 border-2 border-amber-300 rounded-2xl p-5 space-y-3">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-2 text-amber-950 font-bold text-sm">
                <ShieldAlert className="w-5 h-5 text-amber-700" />
                <span>{oneTimeCred.actionLabel} — One-Time Temporary Credentials</span>
              </div>
              <button
                type="button"
                onClick={() => setOneTimeCred(null)}
                className="p-1 text-amber-800 hover:bg-amber-100 rounded-lg"
                aria-label="Dismiss credentials"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-amber-900">
              Share these credentials securely with the staff member. This temporary password is
              shown <strong>only once</strong> and cannot be retrieved again; the staff member must
              change it on first login.
            </p>
            <div className="grid sm:grid-cols-4 gap-3 bg-white rounded-xl p-3.5 border border-amber-200 text-xs">
              <div>
                <div className="text-slate-500">Login Email</div>
                <div className="font-semibold text-slate-900 break-all">{oneTimeCred.email}</div>
              </div>
              <div>
                <div className="text-slate-500">Role</div>
                <div className="font-semibold text-slate-900">{oneTimeCred.role}</div>
              </div>
              <div>
                <div className="text-slate-500">Department</div>
                <div className="font-semibold text-slate-900">
                  {oneTimeCred.departmentName || "Administration"}
                </div>
              </div>
              <div>
                <div className="text-slate-500">Temporary Password</div>
                <div className="flex items-center gap-2">
                  <code className="font-mono font-bold text-rose-700 bg-rose-50 px-2 py-0.5 rounded">
                    {oneTimeCred.temporaryPassword}
                  </code>
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard?.writeText(oneTimeCred.temporaryPassword);
                      showToast("Temporary password copied", "info");
                    }}
                    className="p-1 rounded hover:bg-slate-100 text-slate-600"
                    title="Copy temporary password"
                  >
                    <Copy className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Create Staff Account */}
        <form
          onSubmit={handleCreateStaff}
          className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4"
        >
          <div className="flex items-center gap-2 font-semibold text-slate-900 text-sm">
            <UserPlus className="w-4 h-4 text-sky-600" />
            <span>Create Department Staff Account</span>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Full Name"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Institutional Email"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <input
              type="text"
              required
              value={designation}
              onChange={(e) => setDesignation(e.target.value)}
              placeholder="Designation (e.g., Hostel Warden)"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            <select
              value={role}
              onChange={(e) => handleRoleChange(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              {STAFF_ROLE_OPTIONS.map((opt) => (
                <option key={opt.role} value={opt.role}>
                  {opt.label} ({opt.role})
                </option>
              ))}
              <option value="ADMIN">University Admin (ADMIN)</option>
            </select>
            <select
              value={departmentId}
              disabled={role === "ADMIN"}
              onChange={(e) => handleDepartmentChange(Number(e.target.value))}
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white disabled:bg-slate-100"
            >
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <input
              type="text"
              value={officeLocation}
              onChange={(e) => setOfficeLocation(e.target.value)}
              placeholder="Office Location (optional)"
              className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <div className="flex flex-wrap items-center gap-4">
              <label className="flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={autoGeneratePassword}
                  onChange={(e) => setAutoGeneratePassword(e.target.checked)}
                />
                <span>Auto-generate secure temporary password (shown once)</span>
              </label>
              {!autoGeneratePassword && (
                <input
                  type="password"
                  required
                  minLength={8}
                  value={manualPassword}
                  onChange={(e) => setManualPassword(e.target.value)}
                  placeholder="Manual Temporary Password (min 8 chars)"
                  className="rounded-xl border border-slate-300 px-3 py-1.5 text-xs w-64"
                />
              )}
              <label className="flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={autoVerify}
                  onChange={(e) => setAutoVerify(e.target.checked)}
                />
                <span>Verify immediately</span>
              </label>
            </div>
            <button
              type="submit"
              className="px-5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
            >
              Create Staff Account
            </button>
          </div>
        </form>

        {/* Edit Staff Panel */}
        {editing && (
          <form
            onSubmit={handleSaveEdit}
            className="bg-sky-50/70 rounded-2xl border-2 border-sky-300 p-6 space-y-4"
          >
            <div className="flex items-center justify-between">
              <div className="font-semibold text-sm text-sky-950">
                Edit Staff Account: {editing.full_name}
              </div>
              <button
                type="button"
                onClick={() => setEditing(null)}
                className="text-xs text-slate-600 hover:text-slate-900"
              >
                Cancel
              </button>
            </div>
            <div className="grid sm:grid-cols-3 gap-3">
              <input
                type="text"
                required
                value={editFullName}
                onChange={(e) => setEditFullName(e.target.value)}
                placeholder="Full Name"
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              <input
                type="email"
                required
                value={editEmail}
                onChange={(e) => setEditEmail(e.target.value)}
                placeholder="Email"
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              <input
                type="text"
                required
                value={editDesignation}
                onChange={(e) => setEditDesignation(e.target.value)}
                placeholder="Designation"
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              />
            </div>
            <div className="grid sm:grid-cols-4 gap-3">
              <select
                value={editRole}
                onChange={(e) => setEditRole(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {STAFF_ROLE_OPTIONS.map((opt) => (
                  <option key={opt.role} value={opt.role}>
                    {opt.label}
                  </option>
                ))}
                <option value="ADMIN">University Admin</option>
              </select>
              <select
                value={editDepartmentId}
                disabled={editRole === "ADMIN"}
                onChange={(e) => setEditDepartmentId(Number(e.target.value))}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm disabled:bg-slate-100"
              >
                <option value="">Select Department</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={editOfficeLocation}
                onChange={(e) => setEditOfficeLocation(e.target.value)}
                placeholder="Office Location"
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              />
              <select
                value={editVerificationStatus}
                onChange={(e) => setEditVerificationStatus(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="VERIFIED">VERIFIED</option>
                <option value="PENDING">PENDING</option>
                <option value="SUSPENDED">SUSPENDED</option>
                <option value="REJECTED">REJECTED</option>
              </select>
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setEditing(null)}
                className="px-4 py-2 rounded-xl border border-slate-300 bg-white text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
              >
                Save Changes
              </button>
            </div>
          </form>
        )}

        {/* Staff Directory */}
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2">
              <UserCheck className="w-5 h-5 text-teal-600" />
              <span>University Staff &amp; Providers ({filteredStaff.length})</span>
            </h2>
            <select
              value={deptFilter}
              onChange={(e) => setDeptFilter(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-1.5 text-xs bg-white"
            >
              <option value="ALL">All Departments</option>
              {categories.map((c) => (
                <option key={c.id} value={String(c.id)}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
          <div className="divide-y divide-slate-100">
            {filteredStaff.map((s) => (
              <div
                key={s.staff_profile_id}
                className="py-3.5 flex flex-wrap items-center justify-between gap-3"
              >
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-sm text-slate-900">{s.full_name}</span>
                    <StatusBadge status={s.verification_status} />
                    {!s.is_user_active && (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-rose-100 text-rose-800 border border-rose-200">
                        DEACTIVATED
                      </span>
                    )}
                    {s.must_change_password && (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">
                        TEMP PASSWORD PENDING
                      </span>
                    )}
                    {s.is_demo && (
                      <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-100 text-amber-800">
                        DEMO
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-600 mt-0.5">
                    <strong>{formatRoleLabel(s.role)}</strong> ({s.role}) •{" "}
                    {s.department_name || "Unassigned Department"} • {s.email}
                  </div>
                  <div className="text-[11px] text-slate-400">
                    {s.designation}
                    {s.office_location ? ` • ${s.office_location}` : ""}
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  {s.verification_status !== "VERIFIED" && (
                    <button
                      onClick={() => handleVerify(s.staff_profile_id, "VERIFIED")}
                      className="px-3 py-1.5 rounded-lg bg-teal-600 text-white text-xs font-semibold"
                    >
                      Verify
                    </button>
                  )}
                  <button
                    onClick={() => startEdit(s)}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 text-slate-700 hover:bg-slate-50 text-xs font-semibold"
                  >
                    <Edit3 className="w-3.5 h-3.5" />
                    <span>Edit</span>
                  </button>
                  <button
                    onClick={() => handleResetPassword(s)}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-amber-300 text-amber-800 hover:bg-amber-50 text-xs font-semibold"
                  >
                    <KeyRound className="w-3.5 h-3.5" />
                    <span>Reset Password</span>
                  </button>
                  {s.role !== "ADMIN" && (
                    <button
                      onClick={() => handleToggleActive(s)}
                      className={`inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border text-xs font-semibold ${
                        s.is_user_active
                          ? "border-rose-200 text-rose-700 hover:bg-rose-50"
                          : "border-emerald-200 text-emerald-700 hover:bg-emerald-50"
                      }`}
                    >
                      <Power className="w-3.5 h-3.5" />
                      <span>{s.is_user_active ? "Deactivate" : "Reactivate"}</span>
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
