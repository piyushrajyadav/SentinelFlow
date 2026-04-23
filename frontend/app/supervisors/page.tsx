"use client";
import { useState, useEffect } from "react";
import { api } from "../../lib/api";
import Link from "next/link";

const AGGRESSIVENESS_OPTIONS = ["aggressive", "normal", "conservative"];
const MODEL_OPTIONS = ["groq", "gemini"];

export default function SupervisorsPage() {
  const [supervisors, setSupervisors] = useState<any[]>([]);
  const [form, setForm] = useState({
    name: "",
    base_instruction: "",
    wake_aggressiveness: "normal",
    model_preference: "groq",
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadSupervisors();
  }, []);

  async function loadSupervisors() {
    try {
      const data = await api.supervisors.list();
      setSupervisors(data);
    } catch (e) {
      console.error("Failed to load supervisors", e);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      await api.supervisors.create(form);
      setForm({ name: "", base_instruction: "", wake_aggressiveness: "normal", model_preference: "groq" });
      await loadSupervisors();
    } catch (err) {
      alert("Failed to create supervisor");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#0B0F19] text-gray-100 p-8 relative overflow-hidden">
      {/* Ambient background glows */}
      <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-blue-600/20 rounded-full blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-purple-600/20 rounded-full blur-[120px] pointer-events-none" />
      
      <div className="max-w-4xl mx-auto relative z-10">
        <div className="flex items-center justify-between mb-10">
          <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent">
            Supervisor Templates
          </h1>
          <Link href="/runs" className="text-sm text-indigo-400 hover:text-indigo-300 transition-colors flex items-center cursor-pointer">
            → View Runs
          </Link>
        </div>

        {/* Create Form */}
        <form onSubmit={handleSubmit} className="bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl p-8 mb-10 space-y-5 shadow-2xl">
          <h2 className="text-xl font-semibold text-gray-100 mb-4 bg-gradient-to-r from-blue-300 to-indigo-300 bg-clip-text text-transparent">Create New Supervisor</h2>

          <div>
            <label className="block text-sm text-gray-400 mb-1">Name</label>
            <input
              type="text"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-3 text-gray-100 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none transition-all"
              placeholder="e.g. Standard Order Supervisor"
              required
            />
          </div>

          <div>
            <label className="block text-sm text-gray-400 mb-1">Base Instruction</label>
            <textarea
              value={form.base_instruction}
              onChange={(e) => setForm({ ...form, base_instruction: e.target.value })}
              className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-3 text-gray-100 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none h-32 resize-none transition-all"
              placeholder="Instructions for the AI supervisor..."
              required
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm text-gray-400 mb-1">Wake Aggressiveness</label>
              <select
                value={form.wake_aggressiveness}
                onChange={(e) => setForm({ ...form, wake_aggressiveness: e.target.value })}
                className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-3 text-gray-100 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none transition-all cursor-pointer"
              >
                {AGGRESSIVENESS_OPTIONS.map((o) => (
                  <option key={o} value={o}>{o}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Model Preference</label>
              <select
                value={form.model_preference}
                onChange={(e) => setForm({ ...form, model_preference: e.target.value })}
                className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-3 text-gray-100 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none transition-all cursor-pointer"
              >
                {MODEL_OPTIONS.map((o) => (
                  <option key={o} value={o}>{o}</option>
                ))}
              </select>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 shadow-lg shadow-blue-500/20 text-white font-medium py-3 rounded-xl transition-all hover:scale-[1.01] cursor-pointer disabled:opacity-50 disabled:hover:scale-100 mt-2"
          >
            {loading ? "Creating..." : "Create Supervisor"}
          </button>
        </form>

        {/* List */}
        <div className="space-y-4">
          {supervisors.map((s) => (
            <div key={s.id} className="bg-white/5 backdrop-blur-sm border border-white/10 rounded-2xl p-6 hover:shadow-xl hover:shadow-indigo-500/10 hover:-translate-y-1 transition-all duration-300 cursor-pointer relative overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-r from-blue-500/0 via-indigo-500/0 to-purple-500/0 group-hover:from-blue-500/5 group-hover:to-purple-500/5 transition-all duration-500 pointer-events-none" />
              <div className="flex items-center justify-between mb-3 relative z-10">
                <h3 className="font-semibold text-gray-100">{s.name}</h3>
                <span className={`text-xs px-2 py-1 rounded-full ${
                  s.wake_aggressiveness === "aggressive" ? "bg-red-900/50 text-red-400" :
                  s.wake_aggressiveness === "conservative" ? "bg-green-900/50 text-green-400" :
                  "bg-yellow-900/50 text-yellow-400"
                }`}>
                  {s.wake_aggressiveness}
                </span>
              </div>
              <p className="text-sm text-gray-300 line-clamp-2 leading-relaxed relative z-10">{s.base_instruction}</p>
              <div className="flex items-center justify-between mt-4 relative z-10">
                <p className="text-xs text-indigo-400 bg-indigo-500/10 px-2 py-1 rounded-md font-medium">Model: {s.model_preference}</p>
                <p className="text-xs text-gray-500 font-mono">ID: {s.id?.slice(0, 8)}</p>
              </div>
            </div>
          ))}
          {supervisors.length === 0 && (
            <p className="text-center text-gray-600 py-8">No supervisors yet. Create one above.</p>
          )}
        </div>
      </div>
    </div>
  );
}
