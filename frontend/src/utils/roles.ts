import { UserRole } from "../types";

export const DEPARTMENT_STAFF_ROLES: UserRole[] = [
  "COUNSELLOR",
  "ACADEMIC_COORDINATOR",
  "WELFARE_OFFICER",
  "CAREER_ADVISOR",
  "FINANCIAL_ASSISTANCE_OFFICER",
  "HOSTEL_WARDEN",
  "ANTI_RAGGING_OFFICER",
  "COMMITTEE_OFFICER",
  "ACCESSIBILITY_COORDINATOR",
  "HEALTH_CENTRE_STAFF",
  "PEER_SUPPORT_COORDINATOR",
];

export interface StaffRoleOption {
  role: UserRole;
  label: string;
  departmentSlug: string;
  defaultDepartmentName: string;
}

export const STAFF_ROLE_OPTIONS: StaffRoleOption[] = [
  {
    role: "COUNSELLOR",
    label: "Counsellor",
    departmentSlug: "counselling-mental-wellbeing",
    defaultDepartmentName: "Counselling & Mental Wellbeing Cell",
  },
  {
    role: "ACADEMIC_COORDINATOR",
    label: "Academic Coordinator",
    departmentSlug: "academic-mentoring",
    defaultDepartmentName: "Academic Mentoring Cell",
  },
  {
    role: "WELFARE_OFFICER",
    label: "Welfare Officer",
    departmentSlug: "student-welfare",
    defaultDepartmentName: "Student Welfare Department",
  },
  {
    role: "CAREER_ADVISOR",
    label: "Career Advisor",
    departmentSlug: "career-guidance",
    defaultDepartmentName: "Career Guidance & Placement Cell",
  },
  {
    role: "FINANCIAL_ASSISTANCE_OFFICER",
    label: "Financial Assistance Officer",
    departmentSlug: "financial-assistance",
    defaultDepartmentName: "Financial Assistance Cell",
  },
  {
    role: "HOSTEL_WARDEN",
    label: "Hostel Warden",
    departmentSlug: "hostel-accommodation",
    defaultDepartmentName: "Hostel & Accommodation Office",
  },
  {
    role: "ANTI_RAGGING_OFFICER",
    label: "Anti-Ragging Officer",
    departmentSlug: "anti-ragging-cell",
    defaultDepartmentName: "Anti-Ragging Cell",
  },
  {
    role: "COMMITTEE_OFFICER",
    label: "ICC Committee Officer",
    departmentSlug: "internal-complaints-committee",
    defaultDepartmentName: "Internal Complaints Committee",
  },
  {
    role: "ACCESSIBILITY_COORDINATOR",
    label: "Accessibility Coordinator",
    departmentSlug: "accessibility-cell",
    defaultDepartmentName: "Equal Opportunity & Accessibility Cell",
  },
  {
    role: "HEALTH_CENTRE_STAFF",
    label: "Campus Health Centre Staff",
    departmentSlug: "campus-health-centre",
    defaultDepartmentName: "Campus Health Centre",
  },
  {
    role: "PEER_SUPPORT_COORDINATOR",
    label: "Peer Support Coordinator",
    departmentSlug: "peer-support-network",
    defaultDepartmentName: "Peer Support & Mentoring Network",
  },
];

export function isStaffRole(role?: string | null): boolean {
  if (!role) return false;
  return DEPARTMENT_STAFF_ROLES.includes(role as UserRole);
}

export function getHomePathForRole(role?: string | null, mustChangePassword?: boolean): string {
  if (mustChangePassword) return "/change-password";
  if (role === "ADMIN") return "/admin";
  if (isStaffRole(role)) return "/staff";
  return "/student";
}

export function formatRoleLabel(role?: string | null): string {
  if (!role) return "";
  const found = STAFF_ROLE_OPTIONS.find((r) => r.role === role);
  if (found) return found.label;
  return role.replace(/_/g, " ");
}
