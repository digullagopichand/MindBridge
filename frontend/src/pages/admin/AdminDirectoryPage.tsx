import React, { useEffect, useState } from "react";
import { Building2, Plus } from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import { SupportCategory } from "../../types";
import { useToast } from "../../contexts/ToastContext";

export const AdminDirectoryPage: React.FC = () => {
  const { showToast } = useToast();
  const [categories, setCategories] = useState<SupportCategory[]>([]);

  // New Category form
  const [catName, setCatName] = useState("");
  const [catSlug, setCatSlug] = useState("");
  const [triageKey, setTriageKey] = useState("general_welfare");
  const [catDesc, setCatDesc] = useState("");
  const [catEmail, setCatEmail] = useState("");

  // New Service form
  const [svcCatId, setSvcCatId] = useState<number | "">("");
  const [svcName, setSvcName] = useState("");
  const [svcDesc, setSvcDesc] = useState("");

  const load = () => {
    api.get<SupportCategory[]>("/api/directory/categories").then((res) => {
      setCategories(res.data);
      if (res.data.length > 0 && !svcCatId) setSvcCatId(res.data[0].id);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/admin/categories", {
        name: catName,
        slug: catSlug || catName.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
        triage_key: triageKey,
        description: catDesc,
        contact_email: catEmail || undefined,
      });
      setCatName("");
      setCatSlug("");
      setCatDesc("");
      setCatEmail("");
      showToast("Support department created", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not create department", "error");
    }
  };

  const handleCreateService = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!svcCatId) return;
    try {
      await api.post("/api/admin/services", {
        category_id: Number(svcCatId),
        name: svcName,
        description: svcDesc,
      });
      setSvcName("");
      setSvcDesc("");
      showToast("Support service added", "success");
      load();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not create service", "error");
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Departments & Support Services</h1>
          <p className="text-sm text-slate-600">
            Dynamically configure university support cells and services.
          </p>
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          <form onSubmit={handleCreateCategory} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2 text-sm">
              <Plus className="w-4 h-4 text-sky-600" />
              <span>Add Support Department / Cell</span>
            </h2>
            <input
              type="text"
              required
              value={catName}
              onChange={(e) => setCatName(e.target.value)}
              placeholder="Department Name (e.g., International Student Cell)"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="text"
                value={catSlug}
                onChange={(e) => setCatSlug(e.target.value)}
                placeholder="Slug (auto if blank)"
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
              <select
                value={triageKey}
                onChange={(e) => setTriageKey(e.target.value)}
                className="rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                <option value="emotional_wellbeing">Emotional Wellbeing</option>
                <option value="academic_support">Academic Support</option>
                <option value="general_welfare">General Welfare</option>
                <option value="financial_assistance">Financial Assistance</option>
                <option value="career_guidance">Career Guidance</option>
                <option value="accommodation_support">Accommodation</option>
                <option value="health_support">Health</option>
                <option value="accessibility_support">Accessibility</option>
                <option value="social_peer_support">Social / Peer</option>
                <option value="safety_protection">Safety & Protection</option>
              </select>
            </div>
            <input
              type="email"
              value={catEmail}
              onChange={(e) => setCatEmail(e.target.value)}
              placeholder="Contact email"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              required
              rows={2}
              value={catDesc}
              onChange={(e) => setCatDesc(e.target.value)}
              placeholder="Department description..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <button type="submit" className="px-4 py-2 rounded-xl bg-sky-600 text-white text-xs font-semibold">
              Create Department
            </button>
          </form>

          <form onSubmit={handleCreateService} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <h2 className="font-semibold text-slate-900 flex items-center gap-2 text-sm">
              <Plus className="w-4 h-4 text-teal-600" />
              <span>Add Support Service</span>
            </h2>
            <select
              value={svcCatId}
              onChange={(e) => setSvcCatId(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <input
              type="text"
              required
              value={svcName}
              onChange={(e) => setSvcName(e.target.value)}
              placeholder="Service Name"
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <textarea
              required
              rows={2}
              value={svcDesc}
              onChange={(e) => setSvcDesc(e.target.value)}
              placeholder="Service description..."
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
            />
            <button type="submit" className="px-4 py-2 rounded-xl bg-teal-600 text-white text-xs font-semibold">
              Add Service
            </button>
          </form>
        </div>

        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
          <h2 className="font-semibold text-slate-900">Configured Departments ({categories.length})</h2>
          <div className="grid md:grid-cols-2 gap-4">
            {categories.map((c) => (
              <div key={c.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70">
                <div className="flex items-center gap-2 font-semibold text-sm text-slate-900">
                  <Building2 className="w-4 h-4 text-sky-600" />
                  <span>{c.name}</span>
                </div>
                <p className="text-xs text-slate-600 mt-1">{c.description}</p>
                <div className="text-[11px] text-slate-500 mt-2">
                  {c.services.length} active service(s) • Triage key: {c.triage_key}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
};
