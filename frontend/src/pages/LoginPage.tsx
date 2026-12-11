import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { KeyRound, LogIn } from "lucide-react";
import { PublicLayout } from "../layouts/PublicLayout";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { getHomePathForRole } from "../utils/roles";

const DEMO_ACCOUNTS = [
  { label: "DEMO Student 1", email: "student1.demo@mindbridge.edu", pass: "DemoStudent123!" },
  { label: "DEMO Student 2", email: "student2.demo@mindbridge.edu", pass: "DemoStudent123!" },
  { label: "DEMO Counsellor", email: "counsellor.demo@mindbridge.edu", pass: "DemoStaff123!" },
  { label: "DEMO Welfare Officer", email: "welfare.demo@mindbridge.edu", pass: "DemoStaff123!" },
  { label: "DEMO Admin", email: "admin.demo@mindbridge.edu", pass: "DemoAdmin123!" },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await login(email, password);
      showToast(`Signed in as ${res.user.full_name}`, "success");
      navigate(getHomePathForRole(res.user.role, res.user.must_change_password));
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Login failed. Please check credentials.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const fillDemo = (acc: (typeof DEMO_ACCOUNTS)[0]) => {
    setEmail(acc.email);
    setPassword(acc.pass);
  };

  return (
    <PublicLayout>
      <div className="max-w-4xl mx-auto px-4 py-12 grid md:grid-cols-2 gap-8 items-start">
        <div className="bg-white rounded-3xl border border-slate-200 p-8 shadow-sm">
          <div className="flex items-center gap-2.5 mb-6">
            <div className="w-10 h-10 rounded-xl bg-sky-100 text-sky-700 flex items-center justify-center">
              <LogIn className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-slate-900">Sign In</h1>
              <p className="text-xs text-slate-500">Access your MindBridge portal</p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@university.edu"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
              />
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 disabled:opacity-60 text-white font-semibold text-sm transition-colors"
            >
              {submitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <p className="text-xs text-slate-600 mt-5 text-center">
            New student?{" "}
            <Link to="/register" className="text-sky-700 font-semibold hover:underline">
              Create a student account
            </Link>
          </p>
        </div>

        <div className="bg-amber-50/70 rounded-3xl border border-amber-200 p-6">
          <div className="flex items-center gap-2 text-amber-900 font-semibold text-sm">
            <KeyRound className="w-4 h-4" />
            <span>Competition Evaluation — DEMO Accounts</span>
          </div>
          <p className="text-xs text-amber-800 mt-1.5 leading-relaxed">
            Click any quick-fill DEMO account below or sign in with any of the 11 department staff
            DEMO accounts using your issued temporary password (password change is required on first
            login). All demo records are clearly labelled DEMO.
          </p>
          <div className="mt-4 space-y-2">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.email}
                type="button"
                onClick={() => fillDemo(acc)}
                className="w-full text-left p-3 rounded-xl bg-white hover:bg-amber-100/60 border border-amber-200 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-slate-900">{acc.label}</span>
                  <span className="text-[10px] font-semibold text-amber-700">Click to fill</span>
                </div>
                <div className="text-xs text-slate-600 mt-0.5">{acc.email}</div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </PublicLayout>
  );
};
