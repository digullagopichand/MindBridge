import React from "react";
import { PublicLayout } from "../layouts/PublicLayout";
import { Shield, Lock, Users, CheckCircle2 } from "lucide-react";

export const AboutPage: React.FC = () => {
  return (
    <PublicLayout>
      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-12 space-y-8">
        <div className="bg-white rounded-3xl border border-slate-200 p-8 shadow-sm">
          <h1 className="text-3xl font-bold text-slate-900">About MindBridge</h1>
          <p className="mt-4 text-slate-600 leading-relaxed">
            Universities often offer over a dozen distinct student support cells—from mental health
            counselling and academic mentoring to financial aid, hostel administration, and safety
            committees—yet students struggle to identify where to go and face weeks of delay or zero
            visibility into their requests.
          </p>
          <p className="mt-3 text-slate-600 leading-relaxed">
            <strong>MindBridge</strong> solves this fragmentation by combining background service
            matching with a verified human support request, appointment scheduling, and end-to-end
            tracking workflow.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6">
            <Shield className="w-6 h-6 text-sky-600 mb-2" />
            <h2 className="font-semibold text-slate-900">Ethical AI Guardrails</h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-600">
              <li className="flex gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                <span>Never diagnoses mental-health conditions or predicts clinical risk.</span>
              </li>
              <li className="flex gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                <span>Never auto-rejects student requests or replaces professional assessment.</span>
              </li>
              <li className="flex gap-2">
                <CheckCircle2 className="w-4 h-4 text-teal-600 shrink-0 mt-0.5" />
                <span>Low-confidence cases automatically suggest clarification or human review.</span>
              </li>
            </ul>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6">
            <Lock className="w-6 h-6 text-teal-600 mb-2" />
            <h2 className="font-semibold text-slate-900">Privacy & Role Separation</h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-600">
              <li className="flex gap-2">
                <Users className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
                <span>Counselling session notes remain strictly private to the assigned counsellor.</span>
              </li>
              <li className="flex gap-2">
                <Users className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
                <span>Welfare officers coordinate logistics without seeing private clinical notes.</span>
              </li>
              <li className="flex gap-2">
                <Users className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
                <span>Multi-university isolation keeps institutional data separated.</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </PublicLayout>
  );
};
