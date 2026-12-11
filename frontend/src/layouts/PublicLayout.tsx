import React from "react";
import { Link, useLocation } from "react-router-dom";
import { HeartHandshake, Menu, X } from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { getHomePathForRole } from "../utils/roles";

export const PublicLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth();
  const [menuOpen, setMenuOpen] = React.useState(false);
  const location = useLocation();

  const dashboardPath = getHomePathForRole(user?.role, user?.must_change_password);

  const navLinkClass = (path: string) =>
    `text-sm font-medium transition-colors ${
      location.pathname === path ? "text-sky-700" : "text-slate-600 hover:text-sky-700"
    }`;

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-sky-600 to-teal-600 flex items-center justify-center text-white shadow-sm">
              <HeartHandshake className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-lg text-slate-900 tracking-tight">MindBridge</span>
              <span className="hidden sm:inline-block ml-2 text-xs px-2 py-0.5 rounded-full bg-sky-50 text-sky-700 border border-sky-200 font-medium">
                Wellbeing Routing
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-7">
            <Link to="/" className={navLinkClass("/")}>
              Home
            </Link>
            <Link to="/about" className={navLinkClass("/about")}>
              About
            </Link>
            <Link to="/directory" className={navLinkClass("/directory")}>
              Support Directory
            </Link>
            {user ? (
              <Link
                to={dashboardPath}
                className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-medium shadow-sm"
              >
                Open Dashboard
              </Link>
            ) : (
              <div className="flex items-center gap-3">
                <Link
                  to="/login"
                  className="px-4 py-2 rounded-xl text-sm font-medium text-slate-700 hover:bg-slate-100"
                >
                  Log in
                </Link>
                <Link
                  to="/register"
                  className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-medium shadow-sm"
                >
                  Student Sign Up
                </Link>
              </div>
            )}
          </nav>

          <button
            className="md:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
            onClick={() => setMenuOpen(!menuOpen)}
            aria-label="Toggle navigation"
          >
            {menuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {menuOpen && (
          <div className="md:hidden border-t border-slate-200 bg-white px-4 py-3 space-y-2">
            <Link to="/" onClick={() => setMenuOpen(false)} className="block py-1.5 text-sm font-medium text-slate-700">
              Home
            </Link>
            <Link to="/about" onClick={() => setMenuOpen(false)} className="block py-1.5 text-sm font-medium text-slate-700">
              About MindBridge
            </Link>
            <Link to="/directory" onClick={() => setMenuOpen(false)} className="block py-1.5 text-sm font-medium text-slate-700">
              Support Directory
            </Link>
            {user ? (
              <Link to={dashboardPath} onClick={() => setMenuOpen(false)} className="block py-2 text-center rounded-xl bg-sky-600 text-white text-sm font-medium">
                Open Dashboard
              </Link>
            ) : (
              <div className="flex gap-2 pt-2">
                <Link to="/login" onClick={() => setMenuOpen(false)} className="flex-1 py-2 text-center rounded-xl border border-slate-300 text-sm font-medium">
                  Log in
                </Link>
                <Link to="/register" onClick={() => setMenuOpen(false)} className="flex-1 py-2 text-center rounded-xl bg-teal-600 text-white text-sm font-medium">
                  Sign Up
                </Link>
              </div>
            )}
          </div>
        )}
      </header>

      <main className="flex-1">{children}</main>

      <footer className="bg-white border-t border-slate-200 py-8 mt-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <div>
            <strong className="text-slate-700">MindBridge</strong> — Student Wellbeing Triage, Routing & Tracking Platform
          </div>
          <div>
            Non-diagnostic navigation • Confidential human connection • 24x7 National Helpline: 14416 (Tele-MANAS)
          </div>
        </div>
      </footer>
    </div>
  );
};
