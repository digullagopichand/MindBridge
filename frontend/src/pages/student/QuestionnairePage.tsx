import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { useToast } from "../../contexts/ToastContext";
import { EmergencyBanner } from "../../components/EmergencyBanner";
import {
  EmergencyResource,
  SupportProvider,
  SupportRequest,
  TriageResult,
} from "../../types";

const SUPPORT_TYPES = [
  { key: "", label: "I'm not sure — help me figure it out" },
  { key: "emotional_wellbeing", label: "Emotional wellbeing & counselling" },
  { key: "academic_support", label: "Academic pressure & mentoring" },
  { key: "financial_assistance", label: "Financial aid & fees" },
  { key: "accommodation_support", label: "Hostel & accommodation" },
  { key: "career_guidance", label: "Career & placement guidance" },
  { key: "health_support", label: "Physical health & medical care" },
  { key: "social_peer_support", label: "Peer support & campus transition" },
  { key: "accessibility_support", label: "Accessibility & learning accommodations" },
  { key: "safety_protection", label: "Safety, ragging, or harassment concern" },
  { key: "general_welfare", label: "General student welfare" },
];

export const QuestionnairePage: React.FC = () => {
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [step, setStep] = useState(1);
  const [primaryConcernCategory, setPrimaryConcernCategory] = useState("");
  const [concernSummary, setConcernSummary] = useState("");
  const [impactLevel, setImpactLevel] = useState("");
  const [preferredSupportType, setPreferredSupportType] = useState("");
  const [preferredMode, setPreferredMode] = useState("IN_PERSON");
  const [privacyConsent, setPrivacyConsent] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Triage result state
  const [supportRequest, setSupportRequest] = useState<SupportRequest | null>(null);
  const [triage, setTriage] = useState<TriageResult | null>(null);
  const [emergencyResources, setEmergencyResources] = useState<EmergencyResource[]>([]);
  const [providers, setProviders] = useState<SupportProvider[]>([]);
  const [altContacts, setAltContacts] = useState<
    { category_id: number; name: string; contact_email?: string; contact_location?: string }[]
  >([]);

  // Referral creation consent
  const [selectedProviderId, setSelectedProviderId] = useState<number | null>(null);
  const [shareConsent, setShareConsent] = useState(false);
  const [creatingReferral, setCreatingReferral] = useState(false);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!privacyConsent) {
      showToast("Please acknowledge the privacy explanation before submitting.", "error");
      return;
    }
    setSubmitting(true);
    try {
      const { data } = await api.post("/api/triage/questionnaire", {
        primary_concern_category: primaryConcernCategory || undefined,
        concern_summary: concernSummary,
        impact_level: impactLevel || undefined,
        preferred_support_type: preferredSupportType || undefined,
        preferred_mode: preferredMode,
        privacy_consent: privacyConsent,
      });
      setSupportRequest(data.support_request);
      setTriage(data.triage);
      setEmergencyResources(data.emergency_resources || []);
      setProviders(data.matching_providers || []);
      setAltContacts(data.alternative_contacts || []);
      if (data.matching_providers?.length > 0) {
        setSelectedProviderId(data.matching_providers[0].id);
      }
      setStep(4);
      showToast("Support recommendations ready", "success");
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not submit questionnaire", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitReferral = async (requestHumanCoordination: boolean) => {
    if (!supportRequest) return;
    if (!shareConsent) {
      showToast("Please grant explicit consent to share your summary with support staff.", "error");
      return;
    }
    setCreatingReferral(true);
    try {
      const { data } = await api.post("/api/referrals", {
        support_request_id: supportRequest.id,
        provider_id: requestHumanCoordination ? null : selectedProviderId,
        request_human_coordination: requestHumanCoordination,
        consent_granted: shareConsent,
      });
      showToast("Support request submitted! You can track every step.", "success");
      navigate(`/student/referrals/${data.id}`);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not submit support request", "error");
    } finally {
      setCreatingReferral(false);
    }
  };

  return (
    <DashboardLayout>
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Guided Wellbeing Questionnaire</h1>
          <p className="text-sm text-slate-600 mt-1">
            Answer a few short questions so MindBridge can recommend the right campus support
            pathway. Non-essential fields can be skipped.
          </p>
        </div>

        {/* Step Indicator */}
        <div className="flex items-center gap-2 text-xs font-medium">
          {[
            { n: 1, label: "Concern" },
            { n: 2, label: "Preferences" },
            { n: 3, label: "Privacy & Submit" },
            { n: 4, label: "Recommendations & Connect" },
          ].map((s) => (
            <div
              key={s.n}
              className={`flex-1 py-2 px-3 rounded-xl border text-center ${
                step === s.n
                  ? "bg-sky-600 text-white border-sky-600"
                  : step > s.n
                  ? "bg-teal-50 text-teal-800 border-teal-200"
                  : "bg-white text-slate-500 border-slate-200"
              }`}
            >
              {s.n}. {s.label}
            </div>
          ))}
        </div>

        {step < 4 && (
          <form onSubmit={handleAnalyze} className="bg-white rounded-3xl border border-slate-200 p-6 sm:p-8 shadow-sm space-y-6">
            {step === 1 && (
              <div className="space-y-5">
                <div>
                  <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                    What kind of support are you looking for? (Optional)
                  </label>
                  <select
                    value={primaryConcernCategory}
                    onChange={(e) => setPrimaryConcernCategory(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white"
                  >
                    {SUPPORT_TYPES.map((t) => (
                      <option key={t.key} value={t.key}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                    Can you briefly describe your concern? *
                  </label>
                  <textarea
                    required
                    minLength={5}
                    rows={4}
                    value={concernSummary}
                    onChange={(e) => setConcernSummary(e.target.value)}
                    placeholder="Share in your own words what you are experiencing or what help you need..."
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
                  />
                </div>

                <div className="flex justify-end">
                  <button
                    type="button"
                    onClick={() => {
                      if (concernSummary.trim().length < 5) {
                        showToast("Please briefly describe your concern first.", "error");
                        return;
                      }
                      setStep(2);
                    }}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
                  >
                    <span>Next</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-5">
                <div>
                  <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                    How is this affecting your studies or daily activities? (Optional — you may skip)
                  </label>
                  <select
                    value={impactLevel}
                    onChange={(e) => setImpactLevel(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm bg-white"
                  >
                    <option value="">Prefer not to say / Skip</option>
                    <option value="LOW">Mild — manageable, looking for guidance</option>
                    <option value="MODERATE">Moderate — affecting focus or routine</option>
                    <option value="HIGH">High — significantly disrupting studies or wellbeing</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                    What type of support would you prefer? (Optional)
                  </label>
                  <input
                    type="text"
                    value={preferredSupportType}
                    onChange={(e) => setPreferredSupportType(e.target.value)}
                    placeholder="e.g., 1-on-1 counsellor, academic mentor, peer buddy"
                    className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
                  />
                </div>

                <div>
                  <label className="block text-sm font-semibold text-slate-800 mb-1.5">
                    Would you prefer an in-person or online appointment?
                  </label>
                  <div className="grid grid-cols-2 gap-3">
                    {["IN_PERSON", "ONLINE"].map((m) => (
                      <button
                        key={m}
                        type="button"
                        onClick={() => setPreferredMode(m)}
                        className={`py-3 rounded-xl border text-sm font-semibold ${
                          preferredMode === m
                            ? "bg-sky-50 border-sky-500 text-sky-800"
                            : "bg-white border-slate-200 text-slate-700"
                        }`}
                      >
                        {m === "IN_PERSON" ? "In-person on campus" : "Online video/call"}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex justify-between pt-2">
                  <button
                    type="button"
                    onClick={() => setStep(1)}
                    className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-slate-300 text-sm font-medium text-slate-700"
                  >
                    <ArrowLeft className="w-4 h-4" />
                    <span>Back</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setStep(3)}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
                  >
                    <span>Continue to Privacy</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-5">
                <div className="bg-sky-50 border border-sky-200 rounded-2xl p-4 flex gap-3">
                  <ShieldCheck className="w-5 h-5 text-sky-700 shrink-0 mt-0.5" />
                  <div className="text-sm text-sky-950">
                    <div className="font-semibold">Privacy & Non-Diagnostic Notice</div>
                    <p className="text-xs text-sky-900 mt-1 leading-relaxed">
                      MindBridge uses automated routing only to suggest appropriate university
                      support cells. It never diagnoses medical or mental-health conditions. Your
                      concern will NOT be shared with any individual provider until you review the
                      recommendations and explicitly consent in the next step.
                    </p>
                  </div>
                </div>

                <label className="flex items-start gap-3 p-3 rounded-xl border border-slate-200 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={privacyConsent}
                    onChange={(e) => setPrivacyConsent(e.target.checked)}
                    className="mt-1 w-4 h-4 text-sky-600 rounded"
                  />
                  <span className="text-sm text-slate-700">
                    I understand the privacy notice and consent to MindBridge analyzing my request
                    to generate support recommendations.
                  </span>
                </label>

                <div className="flex justify-between">
                  <button
                    type="button"
                    onClick={() => setStep(2)}
                    className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-slate-300 text-sm font-medium text-slate-700"
                  >
                    <ArrowLeft className="w-4 h-4" />
                    <span>Back</span>
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-semibold"
                  >
                    <ClipboardCheck className="w-4 h-4" />
                    <span>{submitting ? "Analyzing..." : "Get Support Recommendations"}</span>
                  </button>
                </div>
              </div>
            )}
          </form>
        )}

        {step === 4 && triage && (
          <div className="space-y-6">
            {triage.safety_flag && (
              <EmergencyBanner guidance={triage.safety_guidance} resources={emergencyResources} />
            )}

            <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-xs font-semibold uppercase tracking-wider text-teal-700">
                    Recommended Support Pathway
                  </div>
                  <h2 className="text-xl font-bold text-slate-900 mt-0.5">
                    {triage.primary_category_label}
                  </h2>
                </div>
                <span className="px-3 py-1 rounded-full text-xs font-semibold bg-sky-50 text-sky-800 border border-sky-200">
                  Confidence: {Math.round(triage.confidence_score * 100)}%
                </span>
              </div>

              <p className="text-sm text-slate-700">{triage.explanation}</p>

              {triage.needs_human_review && (
                <div className="flex items-start gap-2.5 bg-amber-50 border border-amber-200 rounded-xl p-3 text-xs text-amber-900">
                  <AlertCircle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                  <span>
                    {triage.clarification_prompt ||
                      "Human coordinator review is recommended to ensure you receive coordinated multi-service support."}
                  </span>
                </div>
              )}

              <div className="grid sm:grid-cols-2 gap-3">
                {triage.recommended_categories.map((cat) => (
                  <div key={cat.category_key} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                    <div className="font-semibold text-sm text-slate-900">{cat.label}</div>
                    <div className="text-xs text-slate-600 mt-1">{cat.reason}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Verified Human Providers */}
            <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
              <h3 className="text-lg font-semibold text-slate-900 flex items-center gap-2">
                <UserCheck className="w-5 h-5 text-teal-600" />
                <span>Connect with a Verified Support Professional</span>
              </h3>

              {providers.length > 0 ? (
                <div className="space-y-3">
                  {providers.map((p) => (
                    <label
                      key={p.id}
                      className={`block p-4 rounded-2xl border cursor-pointer transition-colors ${
                        selectedProviderId === p.id
                          ? "bg-sky-50/70 border-sky-500"
                          : "bg-white border-slate-200 hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-start gap-3">
                        <input
                          type="radio"
                          name="provider"
                          checked={selectedProviderId === p.id}
                          onChange={() => setSelectedProviderId(p.id)}
                          className="mt-1"
                        />
                        <div className="flex-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-sm text-slate-900">
                              {p.full_name}
                            </span>
                            {p.is_demo && (
                              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-100 text-amber-800 border border-amber-200">
                                DEMO
                              </span>
                            )}
                          </div>
                          <div className="text-xs text-sky-700 font-medium">{p.designation}</div>
                          <div className="text-xs text-slate-500 mt-1">
                            Modes: {p.supported_modes} • {p.available_slots_count} open slot(s)
                          </div>
                        </div>
                      </div>
                    </label>
                  ))}
                </div>
              ) : (
                <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-sm text-amber-900 space-y-2">
                  <div className="font-semibold">No verified provider slots are currently open in this category</div>
                  <p className="text-xs">
                    We will never invent unavailable appointments. You can request immediate human
                    coordination from the Student Welfare Department or contact the support office
                    directly below:
                  </p>
                  <div className="grid sm:grid-cols-2 gap-2 pt-1">
                    {altContacts.map((c) => (
                      <div key={c.category_id} className="bg-white rounded-xl p-2.5 border border-amber-200 text-xs">
                        <div className="font-semibold text-slate-900">{c.name}</div>
                        <div className="text-slate-600">{c.contact_email}</div>
                        <div className="text-slate-500">{c.contact_location}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Explicit Referral Sharing Consent */}
              <label className="flex items-start gap-3 p-3.5 rounded-xl bg-slate-50 border border-slate-200 cursor-pointer">
                <input
                  type="checkbox"
                  checked={shareConsent}
                  onChange={(e) => setShareConsent(e.target.checked)}
                  className="mt-1 w-4 h-4 text-teal-600 rounded"
                />
                <span className="text-xs text-slate-700 leading-relaxed">
                  <strong>Explicit Sharing Consent:</strong> I consent to sharing my support summary
                  and preferred contact mode with the selected verified support professional (or Student
                  Welfare Coordinator) so they can review my support request and offer an appointment.
                </span>
              </label>

              <div className="flex flex-wrap gap-3 pt-1">
                {providers.length > 0 && selectedProviderId && (
                  <button
                    type="button"
                    disabled={creatingReferral}
                    onClick={() => handleSubmitReferral(false)}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-semibold"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    <span>{creatingReferral ? "Submitting..." : "Submit Support Request"}</span>
                  </button>
                )}
                <button
                  type="button"
                  disabled={creatingReferral}
                  onClick={() => handleSubmitReferral(true)}
                  className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white hover:bg-slate-100 border border-slate-300 text-slate-800 text-sm font-semibold"
                >
                  <span>Request Human Welfare Coordination</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
