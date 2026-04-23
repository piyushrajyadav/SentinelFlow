"use client";
import { useState, useEffect } from "react";
import { api } from "../../lib/api";
import Link from "next/link";
import { useRouter } from "next/navigation";

const STATUS_COLORS: Record<string, string> = {
  active: "bg-green-900/50 text-green-400",
  sleeping: "bg-blue-900/50 text-blue-400",
  interrupted: "bg-yellow-900/50 text-yellow-400",
  terminated: "bg-red-900/50 text-red-400",
  completed: "bg-gray-800 text-gray-400",
};

export default function RunsPage() {
  const router = useRouter();
  const [runs, setRuns] = useState<any[]>([]);
  const [supervisors, setSupervisors] = useState<any[]>([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({
    supervisor_id: "",
    order_id: "",
    order_context: JSON.stringify({
      customer_name: "John Doe",
      items: ["Widget Pro", "Gadget X"],
      total_amount: "$149.99",
      created_at: new Date().toISOString(),
    }, null, 2),
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadRuns();
    loadSupervisors();
  }, []);

  async function loadRuns() {
    try { setRuns(await api.runs.list()); } catch (e) { console.error(e); }
  }

  async function loadSupervisors() {
    try { setSupervisors(await api.supervisors.list()); } catch (e) { console.error(e); }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const ctx = JSON.parse(form.order_context);
      await api.runs.create({ supervisor_id: form.supervisor_id, order_id: form.order_id, order_context: ctx });
      setShowModal(false);
      await loadRuns();
    } catch (err) {
      alert("Failed to create run. Check JSON format.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#0B0F19] text-gray-100 p-8 relative overflow-hidden">
      {/* Ambient background glows */}
      <div className="absolute top-[-20%] left-[-10%] w-[50%] h-[50%] bg-blue-600/20 rounded-full blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-20%] right-[-10%] w-[50%] h-[50%] bg-purple-600/20 rounded-full blur-[120px] pointer-events-none" />
      
      <div className="max-w-5xl mx-auto relative z-10">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
            Order Runs
          </h1>
          <div className="flex gap-3">
            <Link href="/supervisors" className="text-sm text-indigo-400 hover:text-indigo-300 transition-colors flex items-center cursor-pointer">
              ← Supervisors
            </Link>
            <button onClick={() => setShowModal(true)} className="bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white text-sm px-5 py-2.5 rounded-xl shadow-lg shadow-blue-500/20 transition-all hover:scale-[1.02] cursor-pointer font-medium">
              + New Run
            </button>
          </div>
        </div>

        {/* Runs Table */}
        <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl overflow-hidden shadow-2xl">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/10 text-sm text-gray-400 bg-black/20">
                <th className="text-left px-5 py-4 font-medium">Order ID</th>
                <th className="text-left px-5 py-4 font-medium">Status</th>
                <th className="text-left px-5 py-4 font-medium">Supervisor</th>
                <th className="text-left px-5 py-4 font-medium">Created</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr
                  key={r.id}
                  onClick={() => router.push(`/runs/${r.id}`)}
                  className="border-b border-white/5 hover:bg-white/10 cursor-pointer transition-all duration-200"
                >
                  <td className="px-5 py-3 font-mono text-sm">{r.order_id}</td>
                  <td className="px-5 py-3">
                    <span className={`text-xs px-2 py-1 rounded-full ${STATUS_COLORS[r.status] || "bg-gray-800 text-gray-400"}`}>
                      {r.status}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-sm text-gray-400">{r.supervisors?.name || "—"}</td>
                  <td className="px-5 py-3 text-sm text-gray-500">{new Date(r.created_at).toLocaleString()}</td>
                </tr>
              ))}
              {runs.length === 0 && (
                <tr><td colSpan={4} className="text-center py-8 text-gray-600">No runs yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>

        {/* New Run Modal */}
        {showModal && (
          <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50">
            <form onSubmit={handleCreate} className="bg-[#131B2F] border border-white/10 rounded-2xl p-7 w-full max-w-lg space-y-5 shadow-2xl shadow-indigo-500/10">
              <h2 className="text-xl font-semibold bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent">Start New Run</h2>

              <div>
                <label className="block text-sm text-gray-400 mb-1">Order ID</label>
                <input
                  type="text" required
                  value={form.order_id}
                  onChange={(e) => setForm({ ...form, order_id: e.target.value })}
                  className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-gray-100 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none transition-all"
                  placeholder="ORD-12345"
                />
              </div>

              <div>
                <label className="block text-sm text-gray-400 mb-1">Supervisor</label>
                <select
                  required
                  value={form.supervisor_id}
                  onChange={(e) => setForm({ ...form, supervisor_id: e.target.value })}
                  className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-gray-100 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none transition-all cursor-pointer"
                >
                  <option value="">Select supervisor...</option>
                  {supervisors.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-sm text-gray-400 mb-1">Order Context (JSON)</label>
                <textarea
                  value={form.order_context}
                  onChange={(e) => setForm({ ...form, order_context: e.target.value })}
                  className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-3 text-gray-100 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none h-32 font-mono text-xs resize-none transition-all"
                />
              </div>

              <div className="flex gap-3 pt-2">
                <button type="submit" disabled={loading} className="flex-1 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-medium py-2.5 rounded-xl transition-all shadow-lg shadow-blue-500/20 hover:scale-[1.02] disabled:opacity-50 disabled:hover:scale-100 cursor-pointer">
                  {loading ? "Starting..." : "Start Run"}
                </button>
                <button type="button" onClick={() => setShowModal(false)} className="px-5 py-2.5 bg-white/5 hover:bg-white/10 border border-white/10 rounded-xl transition-all hover:scale-[1.02] cursor-pointer text-gray-300">
                  Cancel
                </button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
