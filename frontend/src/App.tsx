import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { ToastProvider } from "./contexts/ToastContext";
import { UserRole } from "./types";
import { DEPARTMENT_STAFF_ROLES, getHomePathForRole } from "./utils/roles";

import { LandingPage } from "./pages/LandingPage";
import { AboutPage } from "./pages/AboutPage";
import { DirectoryPage } from "./pages/DirectoryPage";
import { LoginPage } from "./pages/LoginPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ChangePasswordPage } from "./pages/ChangePasswordPage";
import { NotificationsPage } from "./pages/NotificationsPage";

import { StudentDashboard } from "./pages/student/StudentDashboard";
import { QuestionnairePage } from "./pages/student/QuestionnairePage";
import { ChatbotPage } from "./pages/student/ChatbotPage";
import { ProvidersPage } from "./pages/student/ProvidersPage";
import { ReferralsPage } from "./pages/student/ReferralsPage";
import { AppointmentsPage } from "./pages/student/AppointmentsPage";
import { ProfilePage } from "./pages/student/ProfilePage";
import { WellbeingPage } from "./pages/student/WellbeingPage";
import { RewardsPage } from "./pages/student/RewardsPage";

import { CounsellorDashboard } from "./pages/counsellor/CounsellorDashboard";
import { CounsellorReferralsPage } from "./pages/counsellor/CounsellorReferralsPage";
import { AvailabilityPage } from "./pages/counsellor/AvailabilityPage";
import { CounsellorAppointmentsPage } from "./pages/counsellor/CounsellorAppointmentsPage";
import { CounsellorFollowUpsPage } from "./pages/counsellor/CounsellorFollowUpsPage";

import { WelfareDashboard } from "./pages/welfare/WelfareDashboard";
import { WelfareReferralsPage } from "./pages/welfare/WelfareReferralsPage";

import { AdminDashboard } from "./pages/admin/AdminDashboard";
import { AdminDirectoryPage } from "./pages/admin/AdminDirectoryPage";
import { AdminProvidersPage } from "./pages/admin/AdminProvidersPage";
import { AdminAuditPage } from "./pages/admin/AdminAuditPage";

const ProtectedRoute: React.FC<{
  allowedRoles?: UserRole[];
  allowPasswordChange?: boolean;
  children: React.ReactNode;
}> = ({ allowedRoles, allowPasswordChange = false, children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-500">
        Loading MindBridge...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (user.must_change_password && !allowPasswordChange) {
    return <Navigate to="/change-password" replace />;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={getHomePathForRole(user.role, user.must_change_password)} replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <ToastProvider>
        <BrowserRouter>
          <Routes>
            {/* Public Routes */}
            <Route path="/" element={<LandingPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/directory" element={<DirectoryPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route
              path="/change-password"
              element={
                <ProtectedRoute allowPasswordChange>
                  <ChangePasswordPage />
                </ProtectedRoute>
              }
            />

            {/* Shared Authenticated */}
            <Route
              path="/notifications"
              element={
                <ProtectedRoute>
                  <NotificationsPage />
                </ProtectedRoute>
              }
            />

            {/* Student Routes */}
            <Route
              path="/student"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <StudentDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/questionnaire"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <QuestionnairePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/chatbot"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <ChatbotPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/providers"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <ProvidersPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/referrals"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <ReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/referrals/:id"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <ReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/appointments"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <AppointmentsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/wellbeing"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <WellbeingPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/rewards"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <RewardsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/student/profile"
              element={
                <ProtectedRoute allowedRoles={["STUDENT"]}>
                  <ProfilePage />
                </ProtectedRoute>
              }
            />

            {/* Unified Staff Portal Routes (All 11 Departments) */}
            <Route
              path="/staff"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff/referrals"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff/referrals/:id"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff/availability"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <AvailabilityPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff/appointments"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorAppointmentsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff/follow-ups"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorFollowUpsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff/routing"
              element={
                <ProtectedRoute allowedRoles={["WELFARE_OFFICER"]}>
                  <WelfareReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/staff/escalations"
              element={
                <ProtectedRoute allowedRoles={["WELFARE_OFFICER"]}>
                  <WelfareReferralsPage urgentOnly />
                </ProtectedRoute>
              }
            />

            {/* Legacy Counsellor & Welfare Route Aliases -> Common Staff Portal */}
            <Route
              path="/counsellor"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counsellor/referrals"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counsellor/referrals/:id"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counsellor/availability"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <AvailabilityPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counsellor/appointments"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorAppointmentsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/counsellor/follow-ups"
              element={
                <ProtectedRoute allowedRoles={DEPARTMENT_STAFF_ROLES}>
                  <CounsellorFollowUpsPage />
                </ProtectedRoute>
              }
            />

            <Route
              path="/welfare"
              element={
                <ProtectedRoute allowedRoles={["WELFARE_OFFICER"]}>
                  <WelfareDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/welfare/referrals"
              element={
                <ProtectedRoute allowedRoles={["WELFARE_OFFICER"]}>
                  <WelfareReferralsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/welfare/escalations"
              element={
                <ProtectedRoute allowedRoles={["WELFARE_OFFICER"]}>
                  <WelfareReferralsPage urgentOnly />
                </ProtectedRoute>
              }
            />

            {/* Admin Routes */}
            <Route
              path="/admin"
              element={
                <ProtectedRoute allowedRoles={["ADMIN"]}>
                  <AdminDashboard />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/directory"
              element={
                <ProtectedRoute allowedRoles={["ADMIN"]}>
                  <AdminDirectoryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/providers"
              element={
                <ProtectedRoute allowedRoles={["ADMIN"]}>
                  <AdminProvidersPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/admin/audit"
              element={
                <ProtectedRoute allowedRoles={["ADMIN"]}>
                  <AdminAuditPage />
                </ProtectedRoute>
              }
            />

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </ToastProvider>
    </AuthProvider>
  );
};

export default App;
