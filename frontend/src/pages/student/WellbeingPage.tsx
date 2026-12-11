import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BookOpen,
  CheckCircle2,
  Clock,
  Heart,
  Play,
  Plus,
  Sparkles,
  Target,
  Trash2,
} from "lucide-react";
import { DashboardLayout } from "../../layouts/DashboardLayout";
import api from "../../services/api";
import {
  EngagementSummary,
  LearningModule,
  WellbeingActivity,
} from "../../types";
import { useToast } from "../../contexts/ToastContext";
import { formatLocalDateTime } from "../../utils/date";
import { extractApiError } from "../../utils/errors";

const MOODS = [
  { key: "CALM", label: "Calm" },
  { key: "BALANCED", label: "Balanced" },
  { key: "TIRED", label: "Tired" },
  { key: "STRESSED", label: "Stressed" },
  { key: "OVERWHELMED", label: "Overwhelmed" },
];

export const WellbeingPage: React.FC = () => {
  const { showToast } = useToast();
  const [tab, setTab] = useState<"checkin" | "goals" | "activities" | "modules">("checkin");
  const [summary, setSummary] = useState<EngagementSummary | null>(null);
  const [activities, setActivities] = useState<WellbeingActivity[]>([]);
  const [modules, setModules] = useState<LearningModule[]>([]);

  // Check-in form
  const [mood, setMood] = useState("BALANCED");
  const [energy, setEnergy] = useState(3);
  const [stress, setStress] = useState(2);
  const [note, setNote] = useState("");
  const [savingCheckIn, setSavingCheckIn] = useState(false);

  // Goal form
  const [goalTitle, setGoalTitle] = useState("");
  const [goalCategory, setGoalCategory] = useState("STUDY");
  const [goalTarget, setGoalTarget] = useState(3);

  // Active self-care timer
  const [activeActivityKey, setActiveActivityKey] = useState<string | null>(null);
  const [elapsedSeconds, setElapsedSeconds] = useState(0);

  // Module quiz selection
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, number>>({});

  const loadAll = async () => {
    try {
      const [sumRes, libRes] = await Promise.all([
        api.get<EngagementSummary>("/api/engagement/summary"),
        api.get<{ activities: WellbeingActivity[]; modules: LearningModule[] }>("/api/engagement/library"),
      ]);
      setSummary(sumRes.data);
      setActivities(libRes.data.activities);
      setModules(libRes.data.modules);
      if (sumRes.data.today_checkin) {
        setMood(sumRes.data.today_checkin.mood);
        setEnergy(sumRes.data.today_checkin.energy_level);
        setStress(sumRes.data.today_checkin.stress_level);
        setNote(sumRes.data.today_checkin.note || "");
      }
    } catch (err) {
      showToast(extractApiError(err, "Could not load wellbeing data"), "error");
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  useEffect(() => {
    if (!activeActivityKey) return;
    const timer = window.setInterval(() => {
      setElapsedSeconds((s) => s + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [activeActivityKey]);

  const handleSaveCheckIn = async (e: React.FormEvent) => {
    e.preventDefault();
    if (savingCheckIn) return;
    setSavingCheckIn(true);
    try {
      await api.post("/api/engagement/check-ins", {
        mood,
        energy_level: energy,
        stress_level: stress,
        note: note.trim() || undefined,
      });
      showToast("Daily check-in saved", "success");
      await loadAll();
    } catch (err: unknown) {
      showToast(extractApiError(err, "Could not save check-in"), "error");
    } finally {
      setSavingCheckIn(false);
    }
  };

  const handleCreateGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goalTitle.trim()) return;
    try {
      await api.post("/api/engagement/goals", {
        title: goalTitle.trim(),
        category: goalCategory,
        target_count: goalTarget,
      });
      setGoalTitle("");
      showToast("Weekly goal added", "success");
      loadAll();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not create goal", "error");
    }
  };

  const handleLogGoalProgress = async (goalId: number) => {
    try {
      const { data } = await api.post(`/api/engagement/goals/${goalId}/progress`);
      if (data.points_awarded > 0) {
        showToast(`Goal completed! +${data.points_awarded} points earned`, "success");
      } else {
        showToast("Progress updated", "success");
      }
      loadAll();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not update goal", "error");
    }
  };

  const handleDeleteGoal = async (goalId: number) => {
    await api.delete(`/api/engagement/goals/${goalId}`);
    showToast("Goal removed", "info");
    loadAll();
  };

  const handleCompleteActivity = async (activity: WellbeingActivity) => {
    try {
      const { data } = await api.post("/api/engagement/activities/complete", {
        activity_key: activity.key,
        duration_seconds: elapsedSeconds,
      });
      setActiveActivityKey(null);
      setElapsedSeconds(0);
      if (data.points_awarded > 0) {
        showToast(`Activity completed! +${data.points_awarded} points earned`, "success");
      } else {
        showToast("Activity logged for today", "info");
      }
      loadAll();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Could not complete activity", "error");
    }
  };

  const handleCompleteModule = async (mod: LearningModule) => {
    const idx = selectedAnswers[mod.key];
    if (idx === undefined) {
      showToast("Please select an answer for the quick check first.", "error");
      return;
    }
    try {
      const { data } = await api.post("/api/engagement/modules/complete", {
        module_key: mod.key,
        selected_answer_index: idx,
      });
      if (data.points_awarded > 0) {
        showToast(`Module completed! +${data.points_awarded} points earned`, "success");
      } else {
        showToast("Module already completed", "info");
      }
      loadAll();
    } catch (err: any) {
      showToast(err?.response?.data?.detail || "Try reviewing the key points", "error");
    }
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Wellbeing & Self-Care</h1>
            <p className="text-sm text-slate-600">
              Optional daily tools for balance and study focus. They complement, never replace, human support.
            </p>
          </div>
          <Link
            to="/student/questionnaire"
            className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
          >
            Need a Counsellor? Submit Support Request
          </Link>
        </div>

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-2">
          {[
            { key: "checkin", label: "Daily Check-In", icon: <Heart className="w-4 h-4" /> },
            { key: "goals", label: "Personal Goals", icon: <Target className="w-4 h-4" /> },
            { key: "activities", label: "Self-Care Activities", icon: <Sparkles className="w-4 h-4" /> },
            { key: "modules", label: "Stress & Study Modules", icon: <BookOpen className="w-4 h-4" /> },
          ].map((item) => (
            <button
              key={item.key}
              onClick={() => setTab(item.key as typeof tab)}
              className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold border transition-colors ${
                tab === item.key
                  ? "bg-sky-600 text-white border-sky-600"
                  : "bg-white text-slate-700 border-slate-200 hover:bg-slate-50"
              }`}
            >
              {item.icon}
              <span>{item.label}</span>
            </button>
          ))}
        </div>

        {/* Tab 1: Daily Check-in */}
        {tab === "checkin" && (
          <div className="grid lg:grid-cols-2 gap-6 items-start">
            <form onSubmit={handleSaveCheckIn} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-5">
              <div>
                <h2 className="text-lg font-semibold text-slate-900">Today&apos;s Wellbeing Check-In</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Private self-reflection. Check-ins do not earn points and are never used to score distress.
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-2">How do you feel right now?</label>
                <div className="flex flex-wrap gap-2">
                  {MOODS.map((m) => (
                    <button
                      key={m.key}
                      type="button"
                      onClick={() => setMood(m.key)}
                      className={`px-3.5 py-2 rounded-xl text-xs font-semibold border ${
                        mood === m.key
                          ? "bg-sky-600 text-white border-sky-600"
                          : "bg-slate-50 text-slate-700 border-slate-200 hover:bg-sky-50"
                      }`}
                    >
                      {m.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Energy Level: {energy}/5
                  </label>
                  <input
                    type="range"
                    min={1}
                    max={5}
                    value={energy}
                    onChange={(e) => setEnergy(Number(e.target.value))}
                    className="w-full accent-teal-600"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">
                    Stress Level: {stress}/5
                  </label>
                  <input
                    type="range"
                    min={1}
                    max={5}
                    value={stress}
                    onChange={(e) => setStress(Number(e.target.value))}
                    className="w-full accent-sky-600"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">
                  Short Reflection (Optional)
                </label>
                <textarea
                  rows={2}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="One sentence about what helped or felt challenging today..."
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <button
                type="submit"
                disabled={savingCheckIn}
                className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-60 text-white text-sm font-semibold"
              >
                {savingCheckIn ? "Saving..." : "Save Check-In"}
              </button>
            </form>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
              <h2 className="text-base font-semibold text-slate-900">Recent Check-Ins</h2>
              {!summary || summary.recent_checkins.length === 0 ? (
                <p className="text-xs text-slate-500">No check-ins recorded yet.</p>
              ) : (
                <div className="divide-y divide-slate-100">
                  {summary.recent_checkins.map((c) => (
                    <div key={c.id} className="py-3 flex items-start justify-between gap-2">
                      <div>
                        <div className="text-sm font-semibold text-slate-900">{c.mood}</div>
                        <div className="text-xs text-slate-500">
                          Energy {c.energy_level}/5 • Stress {c.stress_level}/5
                        </div>
                        {c.note && <p className="text-xs text-slate-700 mt-1">{c.note}</p>}
                      </div>
                      <span className="text-xs text-slate-400 shrink-0">{c.check_in_date}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab 2: Personal Goals */}
        {tab === "goals" && (
          <div className="grid lg:grid-cols-3 gap-6 items-start">
            <form onSubmit={handleCreateGoal} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Add a Weekly Goal</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Earn +20 reward points when you complete a weekly goal.
                </p>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Goal Title</label>
                <input
                  type="text"
                  required
                  minLength={3}
                  value={goalTitle}
                  onChange={(e) => setGoalTitle(e.target.value)}
                  placeholder="e.g., Review lecture notes for 30 mins"
                  className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
                  <select
                    value={goalCategory}
                    onChange={(e) => setGoalCategory(e.target.value)}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs bg-white"
                  >
                    <option value="STUDY">Study</option>
                    <option value="SLEEP">Sleep</option>
                    <option value="MINDFULNESS">Mindfulness</option>
                    <option value="EXERCISE">Movement</option>
                    <option value="SOCIAL">Social</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Weekly Target</label>
                  <select
                    value={goalTarget}
                    onChange={(e) => setGoalTarget(Number(e.target.value))}
                    className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs bg-white"
                  >
                    {[1, 2, 3, 4, 5, 7].map((n) => (
                      <option key={n} value={n}>
                        {n} time{n > 1 ? "s" : ""}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <button
                type="submit"
                className="w-full inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold"
              >
                <Plus className="w-4 h-4" />
                <span>Create Goal</span>
              </button>
            </form>

            <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
              <h2 className="text-base font-semibold text-slate-900">Your Goals</h2>
              {!summary || summary.goals.length === 0 ? (
                <div className="text-center py-8 bg-slate-50 rounded-xl border border-dashed border-slate-200 text-xs text-slate-600">
                  No personal goals yet. Add a small, achievable goal for this week.
                </div>
              ) : (
                <div className="space-y-3">
                  {summary.goals.map((g) => {
                    const pct = Math.min(100, Math.round((g.completed_count / g.target_count) * 100));
                    const isDone = g.status === "COMPLETED";
                    return (
                      <div key={g.id} className="p-4 rounded-xl border border-slate-200 space-y-2.5">
                        <div className="flex items-start justify-between gap-3">
                          <div>
                            <div className="flex items-center gap-2 flex-wrap">
                              <span className="font-semibold text-sm text-slate-900">{g.title}</span>
                              <span className="text-[11px] px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 font-medium">
                                {g.category}
                              </span>
                              {isDone && (
                                <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 font-semibold">
                                  Completed
                                </span>
                              )}
                            </div>
                            <div className="text-xs text-slate-500 mt-0.5">
                              Progress: {g.completed_count} / {g.target_count}
                            </div>
                          </div>
                          <div className="flex items-center gap-2">
                            {!isDone && (
                              <button
                                onClick={() => handleLogGoalProgress(g.id)}
                                className="px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                              >
                                +1 Progress
                              </button>
                            )}
                            <button
                              onClick={() => handleDeleteGoal(g.id)}
                              className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                              aria-label="Remove goal"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          </div>
                        </div>
                        <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${isDone ? "bg-emerald-500" : "bg-sky-600"}`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        {g.completed_at && (
                          <div className="text-[11px] text-emerald-700">
                            Completed on {formatLocalDateTime(g.completed_at)}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Tab 3: Self-Care Activity Library */}
        {tab === "activities" && (
          <div className="grid md:grid-cols-2 gap-5">
            {activities.map((act) => {
              const isActive = activeActivityKey === act.key;
              const ready = isActive && elapsedSeconds >= act.min_duration_seconds;
              return (
                <div key={act.key} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="text-[11px] font-semibold uppercase tracking-wide text-sky-700">
                        {act.category} • {act.duration_minutes} min
                      </span>
                      <h3 className="text-lg font-bold text-slate-900 mt-0.5">{act.title}</h3>
                    </div>
                    <span className="px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-800 text-xs font-bold shrink-0">
                      +{act.points} pts
                    </span>
                  </div>

                  <p className="text-sm text-slate-600">{act.summary}</p>

                  <ol className="space-y-1.5 text-xs text-slate-700 bg-slate-50 rounded-xl p-3.5 border border-slate-100">
                    {act.steps.map((step, idx) => (
                      <li key={idx} className="flex gap-2">
                        <span className="font-bold text-sky-700">{idx + 1}.</span>
                        <span>{step}</span>
                      </li>
                    ))}
                  </ol>

                  {act.completed_today ? (
                    <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
                      <CheckCircle2 className="w-4 h-4" />
                      <span>Completed today</span>
                    </div>
                  ) : isActive ? (
                    <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                      <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-sky-800">
                        <Clock className="w-4 h-4" />
                        <span>
                          Timer: {elapsedSeconds}s / {act.min_duration_seconds}s
                        </span>
                      </div>
                      <button
                        disabled={!ready}
                        onClick={() => handleCompleteActivity(act)}
                        className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-semibold"
                      >
                        {ready ? `Complete (+${act.points} pts)` : "Keep going..."}
                      </button>
                    </div>
                  ) : (
                    <button
                      onClick={() => {
                        setActiveActivityKey(act.key);
                        setElapsedSeconds(0);
                      }}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold"
                    >
                      <Play className="w-3.5 h-3.5" />
                      <span>Start Guided Activity</span>
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {/* Tab 4: Stress & Study Management Modules */}
        {tab === "modules" && (
          <div className="grid md:grid-cols-2 gap-5">
            {modules.map((mod) => (
              <div key={mod.key} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-semibold uppercase tracking-wide text-teal-700">
                      {mod.category} • {mod.read_minutes} min read
                    </span>
                    <h3 className="text-lg font-bold text-slate-900 mt-0.5">{mod.title}</h3>
                  </div>
                  <span className="px-2.5 py-1 rounded-full bg-amber-50 border border-amber-200 text-amber-800 text-xs font-bold shrink-0">
                    +{mod.points} pts
                  </span>
                </div>

                <p className="text-sm text-slate-600">{mod.summary}</p>

                <ul className="space-y-1.5 text-xs text-slate-700 bg-slate-50 rounded-xl p-3.5 border border-slate-100">
                  {mod.key_points.map((pt, idx) => (
                    <li key={idx} className="flex gap-2">
                      <CheckCircle2 className="w-3.5 h-3.5 text-teal-600 shrink-0 mt-0.5" />
                      <span>{pt}</span>
                    </li>
                  ))}
                </ul>

                {mod.completed ? (
                  <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Module completed</span>
                  </div>
                ) : (
                  <div className="space-y-2.5 pt-1 border-t border-slate-100">
                    <div className="text-xs font-semibold text-slate-800">
                      Quick Check: {mod.check_question}
                    </div>
                    <div className="space-y-1.5">
                      {mod.check_options.map((opt, optIdx) => (
                        <label key={optIdx} className="flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                          <input
                            type="radio"
                            name={`mod-${mod.key}`}
                            checked={selectedAnswers[mod.key] === optIdx}
                            onChange={() =>
                              setSelectedAnswers((prev) => ({ ...prev, [mod.key]: optIdx }))
                            }
                          />
                          <span>{opt}</span>
                        </label>
                      ))}
                    </div>
                    <button
                      onClick={() => handleCompleteModule(mod)}
                      className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-700 text-white text-xs font-semibold"
                    >
                      Verify & Complete (+{mod.points} pts)
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
};
