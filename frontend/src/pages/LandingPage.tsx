import React from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  CalendarCheck,
  Compass,
  HeartHandshake,
  MessageSquareHeart,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { PublicLayout } from "../layouts/PublicLayout";
import { EmergencyBanner } from "../components/EmergencyBanner";

export const LandingPage: React.FC = () => {
  return (
    <PublicLayout>
      {/* Hero */}
      <section className="bg-gradient-to-b from-sky-50 via-white to-slate-50 border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-24 grid lg:grid-cols-2 gap-12 items-center">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-50 border border-teal-200 text-teal-800 text-xs font-semibold mb-5">
              <span>Track 01 • Student Triage & Routing</span>
            </div>
            <h1 className="text-4xl sm:text-5xl font-bold text-slate-900 tracking-tight leading-tight">
              Reach the right university support,{" "}
              <span className="text-sky-700">without the guesswork or wait.</span>
            </h1>
            <p className="mt-5 text-lg text-slate-600 leading-relaxed">
              MindBridge guides students from initial concern to verified human professionals across
              counselling, academic mentoring, welfare, financial aid, hostel support, and campus safety —
              with transparent end-to-end tracking.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to="/register"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white font-semibold shadow-sm"
              >
                <span>Get Started as a Student</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 px-6 py-3.5 rounded-xl bg-white hover:bg-slate-100 text-slate-800 font-semibold border border-slate-300"
              >
                <span>Sign In / Demo Accounts</span>
              </Link>
              <Link
                to="/directory"
                className="inline-flex items-center gap-2 px-5 py-3.5 rounded-xl text-teal-700 hover:bg-teal-50 font-semibold"
              >
                <span>Explore Support Directory</span>
              </Link>
            </div>
            <p className="mt-4 text-xs text-slate-500">
              MindBridge provides non-diagnostic navigation and never replaces qualified professionals.
            </p>
          </div>

          <div className="bg-white rounded-3xl border border-slate-200 shadow-lg p-6 sm:p-8 space-y-5">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-sky-700">
              How MindBridge Connects Students to Real Support
            </h2>
            <div className="space-y-4">
              {[
                {
                  icon: <MessageSquareHeart className="w-5 h-5 text-sky-600" />,
                  title: "1. Share Your Concern Safely",
                  desc: "A short guided form finds the right campus office and flags urgent safety needs right away.",
                },
                {
                  icon: <UserCheck className="w-5 h-5 text-teal-600" />,
                  title: "2. Match with Verified Campus Staff",
                  desc: "Browse verified university counsellors and advisors with real open appointment times.",
                },
                {
                  icon: <CalendarCheck className="w-5 h-5 text-indigo-600" />,
                  title: "3. Consent, Schedule & Track Progress",
                  desc: "You control what is shared. Follow your support request from submission to follow-up.",
                },
              ].map((step, i) => (
                <div key={i} className="flex gap-4 p-4 rounded-2xl bg-slate-50 border border-slate-100">
                  <div className="w-10 h-10 rounded-xl bg-white border border-slate-200 flex items-center justify-center shrink-0">
                    {step.icon}
                  </div>
                  <div>
                    <h3 className="font-semibold text-slate-900 text-sm">{step.title}</h3>
                    <p className="text-xs text-slate-600 mt-1 leading-relaxed">{step.desc}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Key Pillars */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="grid md:grid-cols-3 gap-6">
          <div className="bg-white p-6 rounded-2xl border border-slate-200">
            <Compass className="w-7 h-7 text-sky-600 mb-3" />
            <h3 className="font-semibold text-slate-900">Dynamic University Directory</h3>
            <p className="text-sm text-slate-600 mt-2">
              Configurable across departments—counselling, academic mentoring, financial aid, hostel,
              accessibility, anti-ragging, and peer networks.
            </p>
          </div>
          <div className="bg-white p-6 rounded-2xl border border-slate-200">
            <ShieldCheck className="w-7 h-7 text-teal-600 mb-3" />
            <h3 className="font-semibold text-slate-900">Privacy & Confidentiality First</h3>
            <p className="text-sm text-slate-600 mt-2">
              Strict university isolation, explicit sharing consent, and counsellor-only confidential notes
              hidden from students and non-clinical staff.
            </p>
          </div>
          <div className="bg-white p-6 rounded-2xl border border-slate-200">
            <HeartHandshake className="w-7 h-7 text-indigo-600 mb-3" />
            <h3 className="font-semibold text-slate-900">Built for Human Connection</h3>
            <p className="text-sm text-slate-600 mt-2">
              Every support request tracks real provider acceptance, confirmed appointments,
              attendance, and follow-up.
            </p>
          </div>
        </div>

        <div className="mt-10">
          <EmergencyBanner />
        </div>
      </section>
    </PublicLayout>
  );
};
