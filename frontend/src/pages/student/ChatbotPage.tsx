import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight, Compass, Send, Trash2, User } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { ChatbotSession, SupportProvider, TriageResult } from "../../types";
import { useToast } from "../../contexts/ToastContext";
import { EmergencyBanner } from "../../components/EmergencyBanner";

export const ChatbotPage: React.FC = () => {
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [session, setSession] = useState<ChatbotSession | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [quickReplies, setQuickReplies] = useState<string[]>([
    "I'm struggling to manage academic pressure and I don't know whom to approach.",
    "I've been feeling stressed and having trouble sleeping.",
    "I need help with hostel or financial aid.",
  ]);
  const [triage, setTriage] = useState<TriageResult | null>(null);
  const [providers, setProviders] = useState<SupportProvider[]>([]);
  const [readyForReferral, setReadyForReferral] = useState(false);
  const [converting, setConverting] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  const startNewSession = async () => {
    const { data } = await api.post<ChatbotSession>("/api/triage/chatbot/sessions");
    setSession(data);
    setTriage(null);
    setProviders([]);
    setReadyForReferral(false);
  };

  useEffect(() => {
    api.get<ChatbotSession[]>("/api/triage/chatbot/sessions").then((res) => {
      const open = res.data.find((s) => !s.is_closed);
      if (open) {
        setSession(open);
      } else {
        startNewSession();
      }
    });
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [session?.messages]);

  const sendMessage = async (textToSend?: string) => {
    const msg = (textToSend ?? input).trim();
    if (!msg || !session || sending) return;
    setSending(true);
    if (!textToSend) setInput("");
    try {
      const { data } = await api.post(`/api/triage/chatbot/sessions/${session.id}/message`, {
        message: msg,
      });
      setSession(data.session);
      setTriage(data.triage);
      setQuickReplies(data.quick_replies || []);
      setReadyForReferral(Boolean(data.ready_for_referral));
      setProviders(data.matching_providers || []);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Failed to send message", "error");
    } finally {
      setSending(false);
    }
  };

  const handleConvertToReferral = async () => {
    if (!session) return;
    setConverting(true);
    try {
      const { data } = await api.post(`/api/triage/chatbot/sessions/${session.id}/convert`, {
        preferred_mode: "IN_PERSON",
        privacy_consent: true,
      });
      const defaultProviderId =
        data.matching_providers && data.matching_providers.length > 0
          ? data.matching_providers[0].id
          : null;
      const refRes = await api.post("/api/referrals", {
        support_request_id: data.support_request.id,
        provider_id: defaultProviderId,
        request_human_coordination: !defaultProviderId,
        consent_granted: true,
      });
      showToast("Support request created from your summary!", "success");
      navigate(`/student/referrals/${refRes.data.id}`);
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not submit support request", "error");
    } finally {
      setConverting(false);
    }
  };

  const handleDeleteChat = async () => {
    if (!session) return;
    await api.delete(`/api/triage/chatbot/sessions/${session.id}`);
    showToast("Conversation cleared from your history", "info");
    startNewSession();
  };

  return (
    <DashboardLayout>
      <div className="max-w-4xl mx-auto space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Support Service Navigator</h1>
            <p className="text-xs text-slate-500">
              Guided navigation to help you find the right university office and connect with campus staff.
            </p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleDeleteChat}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-300 bg-white text-xs font-medium text-slate-700 hover:bg-rose-50 hover:text-rose-700"
            >
              <Trash2 className="w-3.5 h-3.5" />
              <span>Clear & Restart</span>
            </button>
          </div>
        </div>

        {session?.safety_triggered && (
          <EmergencyBanner
            guidance={triage?.safety_guidance}
            resources={(triage as any)?.emergency_resources}
          />
        )}

        <div className="bg-white rounded-3xl border border-slate-200 shadow-sm flex flex-col h-[520px]">
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {session?.messages.map((m, idx) => (
              <div
                key={idx}
                className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {m.role === "assistant" && (
                  <div className="w-8 h-8 rounded-full bg-teal-100 text-teal-700 flex items-center justify-center shrink-0">
                    <Compass className="w-4 h-4" />
                  </div>
                )}
                <div
                  className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-line ${
                    m.role === "user"
                      ? "bg-sky-600 text-white"
                      : "bg-slate-100 text-slate-800 border border-slate-200"
                  }`}
                >
                  {m.content}
                </div>
                {m.role === "user" && (
                  <div className="w-8 h-8 rounded-full bg-sky-100 text-sky-700 flex items-center justify-center shrink-0">
                    <User className="w-4 h-4" />
                  </div>
                )}
              </div>
            ))}
            <div ref={bottomRef} />
          </div>

          {/* Quick replies */}
          {quickReplies.length > 0 && (
            <div className="px-5 py-2 border-t border-slate-100 flex flex-wrap gap-2 bg-slate-50/70">
              {quickReplies.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => sendMessage(q)}
                  className="text-xs px-3 py-1.5 rounded-full bg-white border border-sky-200 text-sky-800 hover:bg-sky-50"
                >
                  {q}
                </button>
              ))}
            </div>
          )}

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="p-4 border-t border-slate-200 flex gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type how you're feeling or what kind of help you're looking for..."
              className="flex-1 rounded-xl border border-slate-300 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white text-sm font-semibold"
            >
              <Send className="w-4 h-4" />
              <span>Send</span>
            </button>
          </form>
        </div>

        {/* Action Card when ready */}
        {readyForReferral && triage && (
          <div className="bg-teal-50 border border-teal-200 rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-1.5 text-xs font-bold text-teal-800 uppercase">
                <Compass className="w-4 h-4" />
                <span>Recommended: {triage.primary_category_label}</span>
              </div>
              <p className="text-sm text-teal-950 mt-1">
                {providers.length > 0
                  ? `${providers.length} verified provider(s) match your request. Submit a support request to book an appointment.`
                  : "No direct slots are open right now. A Student Welfare Coordinator will route your support request."}
              </p>
            </div>
            <button
              onClick={handleConvertToReferral}
              disabled={converting}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-sm font-semibold shrink-0"
            >
              <span>{converting ? "Submitting..." : "Submit Support Request"}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
