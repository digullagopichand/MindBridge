export type UserRole =
  | "STUDENT"
  | "COUNSELLOR"
  | "ACADEMIC_COORDINATOR"
  | "WELFARE_OFFICER"
  | "CAREER_ADVISOR"
  | "FINANCIAL_ASSISTANCE_OFFICER"
  | "HOSTEL_WARDEN"
  | "ANTI_RAGGING_OFFICER"
  | "COMMITTEE_OFFICER"
  | "ACCESSIBILITY_COORDINATOR"
  | "HEALTH_CENTRE_STAFF"
  | "PEER_SUPPORT_COORDINATOR"
  | "ADMIN";

export interface University {
  id: number;
  name: string;
  code: string;
  country: string;
  timezone: string;
  emergency_contact_info: string;
  privacy_policy_text: string;
  is_demo: boolean;
}

export interface User {
  id: number;
  university_id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_demo: boolean;
  must_change_password?: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
  university: University;
  provider_id?: number | null;
  staff_verification_status?: string | null;
  department_id?: number | null;
  department_name?: string | null;
  permissions?: Record<string, boolean>;
}

export interface SupportService {
  id: number;
  university_id: number;
  category_id: number;
  name: string;
  description: string;
  eligibility?: string | null;
  delivery_modes: string;
  typical_response_hours: number;
  fallback_contact?: string | null;
  is_active: boolean;
  is_demo: boolean;
}

export interface SupportCategory {
  id: number;
  university_id: number;
  name: string;
  slug: string;
  triage_key: string;
  description: string;
  contact_email?: string | null;
  contact_location?: string | null;
  is_emergency_capable: boolean;
  is_active: boolean;
  is_demo: boolean;
  display_order: number;
  services: SupportService[];
}

export interface Specialization {
  id: number;
  triage_key: string;
  specialization_label: string;
  category_id?: number | null;
}

export interface SupportProvider {
  id: number;
  university_id: number;
  staff_profile_id: number;
  user_id: number;
  full_name: string;
  designation: string;
  department_name?: string | null;
  qualification?: string | null;
  bio?: string | null;
  office_location?: string | null;
  display_title: string;
  languages: string;
  supported_modes: string;
  primary_category_id?: number | null;
  primary_category_name?: string | null;
  primary_service_id?: number | null;
  is_verified: boolean;
  is_active: boolean;
  accepting_referrals: boolean;
  is_demo: boolean;
  specializations: Specialization[];
  available_slots_count: number;
}

export interface AvailabilitySlot {
  id: number;
  provider_id: number;
  university_id: number;
  start_time: string;
  end_time: string;
  mode: string;
  location_or_link?: string | null;
  is_booked: boolean;
  is_active: boolean;
  is_demo: boolean;
}

export interface RecommendedCategory {
  category_key: string;
  label: string;
  score: number;
  reason: string;
}

export interface EmergencyResource {
  label: string;
  contact: string;
  note: string;
}

export interface TriageResult {
  id: number;
  support_request_id: number;
  primary_category_key: string;
  primary_category_label: string;
  recommended_categories: RecommendedCategory[];
  confidence_score: number;
  needs_human_review: boolean;
  safety_flag: boolean;
  safety_guidance?: string | null;
  explanation: string;
  clarification_prompt?: string | null;
  engine_version: string;
  created_at: string;
}

export interface SupportRequest {
  id: number;
  university_id: number;
  student_user_id: number;
  source: string;
  primary_concern_category?: string | null;
  concern_summary: string;
  impact_level?: string | null;
  preferred_support_type?: string | null;
  preferred_mode: string;
  urgency_level: string;
  is_safety_escalated: boolean;
  is_demo: boolean;
  created_at: string;
  triage_result?: TriageResult | null;
}

export interface ReferralHistoryItem {
  id: number;
  referral_id: number;
  previous_status?: string | null;
  new_status: string;
  actor_role: string;
  student_visible_update?: string | null;
  internal_note?: string | null;
  created_at: string;
}

export interface Appointment {
  id: number;
  university_id: number;
  referral_id: number;
  student_user_id: number;
  student_name?: string | null;
  provider_id: number;
  provider_name?: string | null;
  availability_slot_id?: number | null;
  scheduled_start: string;
  scheduled_end: string;
  mode: string;
  location_or_link?: string | null;
  status: string;
  provider_accepted: boolean;
  student_confirmed: boolean;
  notes?: string | null;
  cancellation_reason?: string | null;
  reschedule_reason?: string | null;
  is_demo: boolean;
  created_at: string;
}

export interface SupportSession {
  id: number;
  referral_id: number;
  appointment_id?: number | null;
  provider_id: number;
  attendance_status: string;
  support_delivered: boolean;
  session_summary_for_student?: string | null;
  confidential_notes?: string | null;
  recommended_next_step?: string | null;
  session_completed_at?: string | null;
  created_at: string;
}

export interface FollowUp {
  id: number;
  referral_id: number;
  student_user_id: number;
  provider_id?: number | null;
  reason: string;
  target_date?: string | null;
  appointment_id?: number | null;
  status: string;
  created_at: string;
}

export interface Referral {
  id: number;
  university_id: number;
  support_request_id: number;
  student_user_id: number;
  student_name?: string | null;
  student_email?: string | null;
  category_id?: number | null;
  category_name?: string | null;
  service_id?: number | null;
  service_name?: string | null;
  provider_id?: number | null;
  provider_name?: string | null;
  status: string;
  priority: string;
  student_consent_granted: boolean;
  needs_human_coordination: boolean;
  welfare_coordination_notes?: string | null;
  decline_reason?: string | null;
  concern_summary?: string | null;
  triage_primary_label?: string | null;
  triage_confidence?: number | null;
  is_safety_escalated: boolean;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
  history: ReferralHistoryItem[];
  appointments: Appointment[];
  sessions: SupportSession[];
  follow_ups: FollowUp[];
}

export interface NotificationItem {
  id: number;
  user_id: number;
  title: string;
  message: string;
  notification_type: string;
  related_entity_type?: string | null;
  related_entity_id?: number | null;
  is_read: boolean;
  email_dispatched: boolean;
  created_at: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

export interface ChatbotSession {
  id: number;
  university_id: number;
  student_user_id: number;
  title: string;
  messages: ChatMessage[];
  detected_categories: RecommendedCategory[];
  current_stage: string;
  safety_triggered: boolean;
  is_closed: boolean;
  created_at: string;
  updated_at: string;
}

export interface AnalyticsSummary {
  total_submitted_requests: number;
  total_referrals: number;
  requests_awaiting_assignment: number;
  accepted_referrals: number;
  confirmed_appointments: number;
  completed_support_connections: number;
  pending_follow_ups: number;
  unresolved_referrals: number;
  urgent_safety_cases: number;
  average_provider_response_hours: number | null;
  referral_status_distribution: Record<string, number>;
}

export interface RewardTransaction {
  id: number;
  activity_type: string;
  points: number;
  title: string;
  description?: string | null;
  reference_type?: string | null;
  reference_id?: number | null;
  created_at: string;
}

export interface AchievementBadge {
  key: string;
  title: string;
  description: string;
  earned: boolean;
  progress: string;
}

export interface WellbeingCheckIn {
  id: number;
  mood: string;
  energy_level: number;
  stress_level: number;
  note?: string | null;
  check_in_date: string;
  created_at: string;
}

export interface StudentGoal {
  id: number;
  title: string;
  category: string;
  target_count: number;
  completed_count: number;
  week_start: string;
  status: string;
  completed_at?: string | null;
  created_at: string;
}

export interface ActivityHistoryItem {
  kind: string;
  title: string;
  detail: string;
  points_earned?: number | null;
  created_at: string;
}

export interface EngagementSummary {
  total_points: number;
  point_rules: Record<string, number>;
  recent_transactions: RewardTransaction[];
  transactions: RewardTransaction[];
  badges: AchievementBadge[];
  today_checkin?: WellbeingCheckIn | null;
  recent_checkins: WellbeingCheckIn[];
  goals: StudentGoal[];
  recent_completions_count: number;
  activity_history: ActivityHistoryItem[];
}

export interface WellbeingActivity {
  key: string;
  title: string;
  category: string;
  duration_minutes: number;
  min_duration_seconds: number;
  points: number;
  summary: string;
  steps: string[];
  completed_today: boolean;
}

export interface LearningModule {
  key: string;
  title: string;
  category: string;
  read_minutes: number;
  points: number;
  summary: string;
  key_points: string[];
  check_question: string;
  check_options: string[];
  completed: boolean;
}
