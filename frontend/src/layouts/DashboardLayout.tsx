import React from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Award,
  Bell,
  Building2,
  Calendar,
  ClipboardList,
  Compass,
  FileCheck2,
  HeartHandshake,
  LayoutDashboard,
  LogOut,
  Menu,
  Shield,
  Sparkles,
  Users,
  UserCheck,
  X,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import api from "../services/api";
import { formatRoleLabel, isStaffRole } from "../utils/roles";

interface NavItem {
  label: string;
  path: string;
  icon: React.ReactNode;
}

export const DashboardLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, university, departmentName, permissions, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = React.useState(false);
  const [unreadCount, setUnreadCount] = React.useState(0);

  React.useEffect(() => {
    let active = true;
    api
      .get("/api/notifications")
      .then((res) => {
        if (active && Array.isArray(res.data)) {
          setUnreadCount(res.data.filter((n: { is_read: boolean }) => !n.is_read).length);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [location.pathname]);

  const role = user?.role;

  const navItems: NavItem[] = React.useMemo(() => {
    if (role === "STUDENT") {
      return [
        { label: "Dashboard", path: "/student", icon: <LayoutDashboard className="w-4 h-4" /> },
        { label: "Request Support", path: "/student/questionnaire", icon: <ClipboardList className="w-4 h-4" /> },
        { label: "Support Requests", path: "/student/referrals", icon: <Activity className="w-4 h-4" /> },
        { label: "Appointments", path: "/student/appointments", icon: <Calendar className="w-4 h-4" /> },
        { label: "Wellbeing & Goals", path: "/student/wellbeing", icon: <Sparkles className="w-4 h-4" /> },
        { label: "Rewards & Progress", path: "/student/rewards", icon: <Award className="w-4 h-4" /> },
        { label: "Support Navigator", path: "/student/chatbot", icon: <Compass className="w-4 h-4" /> },
        { label: "Campus Providers", path: "/student/providers", icon: <Users className="w-4 h-4" /> },
        { label: "Profile & Privacy", path: "/student/profile", icon: <Shield className="w-4 h-4" /> },
      ];
    }
    if (isStaffRole(role)) {
      const items: NavItem[] = [
        { label: "Staff Dashboard", path: "/staff", icon: <LayoutDashboard className="w-4 h-4" /> },
        { label: "Department Requests", path: "/staff/referrals", icon: <ClipboardList className="w-4 h-4" /> },
        { label: "Availability Calendar", path: "/staff/availability", icon: <Calendar className="w-4 h-4" /> },
        { label: "Appointments & Sessions", path: "/staff/appointments", icon: <FileCheck2 className="w-4 h-4" /> },
        { label: "Follow-Ups", path: "/staff/follow-ups", icon: <Activity className="w-4 h-4" /> },
      ];
      if (permissions.can_coordinate_routing) {
        items.push(
          { label: "Cross-Dept Routing", path: "/staff/routing", icon: <Compass className="w-4 h-4" /> },
          { label: "Safety Escalations", path: "/staff/escalations", icon: <Shield className="w-4 h-4" /> }
        );
      }
      return items;
    }
    return [
      { label: "Analytics & Overview", path: "/admin", icon: <LayoutDashboard className="w-4 h-4" /> },
      { label: "Departments & Services", path: "/admin/directory", icon: <Building2 className="w-4 h-4" /> },
      { label: "Staff & Providers", path: "/admin/providers", icon: <UserCheck className="w-4 h-4" /> },
      { label: "Audit & University Config", path: "/admin/audit", icon: <Shield className="w-4 h-4" /> },
    ];
  }, [role, permissions]);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-64 bg-white border-r border-slate-200 flex flex-col transition-transform lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="h-16 px-5 border-b border-slate-200 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-sky-600 to-teal-600 flex items-center justify-center text-white">
              <HeartHandshake className="w-4 h-4" />
            </div>
            <span className="font-bold text-slate-900">MindBridge</span>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1 text-slate-500"
            aria-label="Close sidebar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="px-4 py-3 border-b border-slate-100 bg-sky-50/60">
          <div className="text-xs font-semibold text-sky-800 truncate">
            {university?.name || "University Portal"}
          </div>
          <div className="flex items-center gap-1.5 mt-1 flex-wrap">
            <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-white border border-sky-200 text-sky-700">
              {formatRoleLabel(role)}
            </span>
            {user?.is_demo && (
              <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 border border-amber-200">
                DEMO
              </span>
            )}
          </div>
          {departmentName && (
            <div className="text-[11px] text-slate-600 mt-1 truncate" title={departmentName}>
              {departmentName}
            </div>
          )}
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const active =
              location.pathname === item.path ||
              (item.path !== "/student" &&
                item.path !== "/staff" &&
                item.path !== "/counsellor" &&
                item.path !== "/welfare" &&
                item.path !== "/admin" &&
                location.pathname.startsWith(item.path));
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                  active
                    ? "bg-sky-50 text-sky-800 border border-sky-200"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                {item.icon}
                <span>{item.label}</span>
              </Link>
            );
          })}

          <Link
            to="/notifications"
            onClick={() => setSidebarOpen(false)}
            className={`flex items-center justify-between px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${
              location.pathname === "/notifications"
                ? "bg-sky-50 text-sky-800 border border-sky-200"
                : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            }`}
          >
            <span className="flex items-center gap-3">
              <Bell className="w-4 h-4" />
              <span>Notifications</span>
            </span>
            {unreadCount > 0 && (
              <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-teal-600 text-white">
                {unreadCount}
              </span>
            )}
          </Link>
        </nav>

        <div className="p-4 border-t border-slate-200">
          <div className="text-sm font-semibold text-slate-900 truncate">{user?.full_name}</div>
          <div className="text-xs text-slate-500 truncate">{user?.email}</div>
          <button
            onClick={handleLogout}
            className="mt-3 w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-700 hover:bg-rose-50 hover:text-rose-700 hover:border-rose-200 transition-colors"
          >
            <LogOut className="w-4 h-4" />
            <span>Log out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 sm:px-6 flex items-center justify-between lg:justify-end">
          <button
            onClick={() => setSidebarOpen(true)}
            className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
            aria-label="Open menu"
          >
            <Menu className="w-5 h-5" />
          </button>

          <div className="flex items-center gap-3">
            <Link
              to="/directory"
              className="text-xs sm:text-sm font-medium text-sky-700 hover:text-sky-900 px-3 py-1.5 rounded-lg bg-sky-50 border border-sky-200"
            >
              Campus Support Directory
            </Link>
            <Link
              to="/notifications"
              className="relative p-2 rounded-xl text-slate-600 hover:bg-slate-100"
              aria-label="Notifications"
            >
              <Bell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 w-2.5 h-2.5 rounded-full bg-teal-600 ring-2 ring-white" />
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
      </div>
    </div>
  );
};
