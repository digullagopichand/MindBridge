import React, { useEffect, useState } from "react";
import { Building2, Clock, Mail, MapPin, ShieldAlert, UserCheck } from "lucide-react";
import { PublicLayout } from "../layouts/PublicLayout";
import api from "../services/api";
import { SupportCategory, SupportProvider } from "../types";

export const DirectoryPage: React.FC = () => {
  const [categories, setCategories] = useState<SupportCategory[]>([]);
  const [providers, setProviders] = useState<SupportProvider[]>([]);
  const [selectedTriageKey, setSelectedTriageKey] = useState<string>("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<SupportCategory[]>("/api/directory/categories"),
      api.get<SupportProvider[]>("/api/directory/providers"),
    ])
      .then(([catRes, provRes]) => {
        setCategories(catRes.data);
        setProviders(provRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  const filteredCategories = selectedTriageKey
    ? categories.filter((c) => c.triage_key === selectedTriageKey)
    : categories;

  return (
    <PublicLayout>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">University Support Services Directory</h1>
            <p className="text-slate-600 mt-1">
              Configurable campus support cells and administrator-verified support professionals.
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-500 mb-1">
              Filter by Support Area
            </label>
            <select
              value={selectedTriageKey}
              onChange={(e) => setSelectedTriageKey(e.target.value)}
              className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-sm text-slate-800"
            >
              <option value="">All Support Areas ({categories.length})</option>
              {Array.from(new Set(categories.map((c) => c.triage_key))).map((k) => (
                <option key={k} value={k}>
                  {k.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </div>
        </div>

        {loading ? (
          <div className="text-center py-12 text-slate-500">Loading support directory...</div>
        ) : (
          <>
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
              {filteredCategories.map((cat) => (
                <div
                  key={cat.id}
                  className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col justify-between shadow-sm"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Building2 className="w-5 h-5 text-sky-600 shrink-0" />
                        <h2 className="font-semibold text-slate-900">{cat.name}</h2>
                      </div>
                      {cat.is_emergency_capable && (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-rose-50 text-rose-700 border border-rose-200 shrink-0">
                          <ShieldAlert className="w-3 h-3" />
                          Urgent Ready
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-slate-600 mt-2">{cat.description}</p>

                    {cat.services.length > 0 && (
                      <div className="mt-4 space-y-2">
                        <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                          Available Services
                        </div>
                        {cat.services.map((svc) => (
                          <div key={svc.id} className="bg-slate-50 rounded-xl p-2.5 border border-slate-100">
                            <div className="text-xs font-semibold text-slate-800">{svc.name}</div>
                            <div className="text-xs text-slate-600 mt-0.5">{svc.description}</div>
                            <div className="flex items-center gap-3 mt-1.5 text-[11px] text-slate-500">
                              <span className="flex items-center gap-1">
                                <Clock className="w-3 h-3" /> ~{svc.typical_response_hours}h response
                              </span>
                              <span>{svc.delivery_modes}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="mt-4 pt-3 border-t border-slate-100 text-xs text-slate-500 space-y-1">
                    {cat.contact_location && (
                      <div className="flex items-center gap-1.5">
                        <MapPin className="w-3.5 h-3.5 text-slate-400" />
                        <span>{cat.contact_location}</span>
                      </div>
                    )}
                    {cat.contact_email && (
                      <div className="flex items-center gap-1.5">
                        <Mail className="w-3.5 h-3.5 text-slate-400" />
                        <span>{cat.contact_email}</span>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div className="pt-6">
              <h2 className="text-xl font-bold text-slate-900 mb-4 flex items-center gap-2">
                <UserCheck className="w-5 h-5 text-teal-600" />
                <span>Verified Active Support Professionals</span>
              </h2>
              {providers.length === 0 ? (
                <div className="bg-white rounded-2xl border border-slate-200 p-6 text-sm text-slate-600">
                  No verified professionals currently have published profiles in this directory.
                </div>
              ) : (
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
                  {providers.map((p) => (
                    <div key={p.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
                      <div className="flex items-center justify-between gap-2">
                        <h3 className="font-semibold text-slate-900">{p.full_name}</h3>
                        {p.is_demo && (
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-amber-100 text-amber-800 border border-amber-200">
                            DEMO ACCOUNT
                          </span>
                        )}
                      </div>
                      <p className="text-xs font-medium text-sky-700 mt-0.5">{p.designation}</p>
                      <p className="text-xs text-slate-500 mt-1">
                        {p.primary_category_name || "University Support"} • {p.supported_modes}
                      </p>
                      {p.bio && <p className="text-sm text-slate-600 mt-3">{p.bio}</p>}
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {p.specializations.map((s) => (
                          <span
                            key={s.id}
                            className="text-[11px] px-2 py-0.5 rounded-full bg-teal-50 text-teal-800 border border-teal-200"
                          >
                            {s.specialization_label}
                          </span>
                        ))}
                      </div>
                      <div className="mt-4 text-xs font-medium text-teal-700">
                        {p.available_slots_count} upcoming available appointment slot(s)
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </PublicLayout>
  );
};
