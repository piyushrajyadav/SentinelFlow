"use client";
import { useState, useEffect, useCallback } from "react";
import { api } from "../../../lib/api";
import Link from "next/link";
import { useParams } from "next/navigation";

const EVENT_TYPES = [
  "order_created", "payment_confirmed", "payment_failed",
  "shipment_created", "shipment_delayed", "delivered",
  "refund_requested", "customer_message_received", "no_update_for_n_hours",
];

const TYPE_STYLES: Record<string, string> = {
  event: "border-l-blue-400 bg-blue-900/10 shadow-[inset_4px_0_0_0_rgba(96,165,250,1)]",
  action: "border-l-green-400 bg-green-900/10 shadow-[inset_4px_0_0_0_rgba(74,222,128,1)]",
  sleep: "border-l-gray-500 bg-gray-800/20 shadow-[inset_4px_0_0_0_rgba(156,163,175,1)]",
  wakeup: "border-l-orange-400 bg-orange-900/10 shadow-[inset_4px_0_0_0_rgba(251,146,60,1)]",
  instruction: "border-l-purple-400 bg-purple-900/10 shadow-[inset_4px_0_0_0_rgba(192,132,252,1)]",
  reasoning: "border-l-yellow-400 bg-yellow-900/10 shadow-[inset_4px_0_0_0_rgba(250,204,21,1)]",
  final_output: "border-l-pink-400 bg-gradient-to-r from-pink-900/10 to-purple-900/10 shadow-[inset_4px_0_0_0_rgba(244,114,182,1)]",
};

const STATUS_COLORS: Record<string, string> = {
  active: "bg-green-900/50 text-green-400",
  sleeping: "bg-blue-900/50 text-blue-400",
  interrupted: "bg-yellow-900/50 text-yellow-400",
  terminated: "bg-red-900/50 text-red-400",
  completed: "bg-gray-800 text-gray-400",
};

export default function RunDetailPage() {
  const params = useParams();
  const runId = params.id as string;
  const [run, setRun] = useState<any>(null);
  const [selectedEvent, setSelectedEvent] = useState("payment_failed");
  const [instruction, setInstruction] = useState("");
  const [eventLoading, setEventLoading] = useState(false);
  const [instrLoading, setInstrLoading] = useState(false);

  const loadRun = useCallback(async () => {
    try {
      const data = await api.runs.get(runId);
      setRun(data);
    } catch (e) {
      console.error(e);
    }
  }, [runId]);

  useEffect(() => {
    loadRun();
    const interval = setInterval(() => {
      loadRun();
    }, 5000);
    return () => clearInterval(interval);
  }, [loadRun]);

  async function injectEvent() {
    setEventLoading(true);
    try {
      await api.runs.injectEvent(runId, { type: selectedEvent, data: {} });
      setTimeout(loadRun, 1000);
    } catch (e) { alert("Failed to inject event"); }
    finally { setEventLoading(false); }
  }

  async function addInstruction() {
    if (!instruction.trim()) return;
    setInstrLoading(true);
    try {
      await api.runs.addInstruction(runId, instruction);
      setInstruction("");
      setTimeout(loadRun, 1000);
    } catch (e) { alert("Failed to add instruction"); }
    finally { setInstrLoading(false); }
  }

  async function handleControl(action: "interrupt" | "resume" | "terminate") {
    try {
      await api.runs[action](runId);
      setTimeout(loadRun, 1000);
    } catch (e) { alert(`Failed to ${action}`); }
  }

  if (!run) {
    return (
      <div className="min-h-screen bg-[#0B0F19] text-gray-100 flex items-center justify-center relative overflow-hidden">
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-64 h-64 bg-indigo-600/30 rounded-full blur-[100px] animate-pulse" />
        <div className="animate-pulse text-indigo-300 font-medium z-10">Loading run data...</div>
      </div>
    );
  }

  const activities = run.activity_log || [];

  return (
    <div className="min-h-screen bg-[#0B0F19] text-gray-100 p-6 relative overflow-hidden">
      {/* Ambient background glows */}
      <div className="absolute top-[-10%] right-[-10%] w-[40%] h-[40%] bg-blue-600/10 rounded-full blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] left-[-10%] w-[40%] h-[40%] bg-purple-600/10 rounded-full blur-[120px] pointer-events-none" />
      
      <div className="max-w-7xl mx-auto relative z-10">
        {/* Top Bar */}
        <div className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-4">
            <Link href="/runs" className="text-indigo-400 hover:text-indigo-300 transition-colors flex items-center cursor-pointer">← Back</Link>
            <h1 className="text-2xl font-bold font-mono">{run.order_id}</h1>
            <span className={`text-xs px-3 py-1 rounded-full ${STATUS_COLORS[run.status] || ""}`}>
              {run.status}
            </span>
          </div>
          <div className="flex gap-3">
            {run.status === "active" && (
              <button onClick={() => handleControl("interrupt")} className="px-5 py-2 bg-yellow-500/10 border border-yellow-500/30 text-yellow-400 rounded-xl text-sm hover:bg-yellow-500/20 transition-all hover:scale-[1.02] cursor-pointer shadow-lg shadow-yellow-500/5">
                ⏸ Interrupt
              </button>
            )}
            {run.status === "interrupted" && (
              <button onClick={() => handleControl("resume")} className="px-5 py-2 bg-green-500/10 border border-green-500/30 text-green-400 rounded-xl text-sm hover:bg-green-500/20 transition-all hover:scale-[1.02] cursor-pointer shadow-lg shadow-green-500/5">
                ▶ Resume
              </button>
            )}
            {(run.status === "active" || run.status === "interrupted") && (
              <button onClick={() => handleControl("terminate")} className="px-5 py-2 bg-red-500/10 border border-red-500/30 text-red-400 rounded-xl text-sm hover:bg-red-500/20 transition-all hover:scale-[1.02] cursor-pointer shadow-lg shadow-red-500/5">
                ⏹ Terminate
              </button>
            )}
          </div>
        </div>

        {/* Main Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: Timeline */}
          <div className="lg:col-span-2 space-y-4">
            <h2 className="text-xl font-semibold bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent mb-4">Timeline</h2>
            {activities.length === 0 && (
              <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl p-8 text-center text-gray-400 shadow-xl">
                No activity yet.
              </div>
            )}
            {activities.map((a: any) => (
              <div
                key={a.id}
                className={`border-l-[3px] rounded-r-xl rounded-l-sm p-5 transition-all duration-300 hover:translate-x-1 ${TYPE_STYLES[a.type] || "border-l-gray-600 bg-white/5 shadow-[inset_4px_0_0_0_rgba(107,114,128,0.5)]"} backdrop-blur-sm border-y border-r border-white/5 shadow-xl`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-semibold uppercase tracking-wider text-gray-400">{a.type}</span>
                  <span className="text-xs text-gray-600">{new Date(a.created_at).toLocaleTimeString()}</span>
                </div>
                <div className="text-sm text-gray-300">
                  {a.type === "event" && (
                    <span>📡 <strong>{a.payload?.type}</strong> {a.payload?.data ? JSON.stringify(a.payload.data) : ""}</span>
                  )}
                  {a.type === "action" && (
                    <span>⚡ <strong>{a.payload?.tool}</strong> → {a.payload?.message || a.payload?.note || JSON.stringify(a.payload)}</span>
                  )}
                  {a.type === "sleep" && (
                    <span>😴 Sleeping for {a.payload?.minutes} min — {a.payload?.reason}</span>
                  )}
                  {a.type === "reasoning" && (
                    <span>🧠 {a.payload?.reasoning}</span>
                  )}
                  {a.type === "instruction" && (
                    <span>📝 {a.payload?.text}</span>
                  )}
                  {a.type === "final_output" && (
                    <pre className="whitespace-pre-wrap text-xs">{JSON.stringify(a.payload, null, 2)}</pre>
                  )}
                </div>
              </div>
            ))}
          </div>

          {/* Right: Controls */}
          <div className="space-y-6">
            {/* Memory Summary */}
            <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl p-6 shadow-2xl">
              <h3 className="text-sm font-semibold text-indigo-300 mb-3 uppercase tracking-wider flex items-center gap-2">🧠 Memory Summary</h3>
              <p className="text-sm text-gray-300 whitespace-pre-wrap leading-relaxed">
                {run.memory_summary || "No memory yet."}
              </p>
            </div>

            {/* Event Injector */}
            <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl p-6 shadow-2xl">
              <h3 className="text-sm font-semibold text-blue-300 mb-4 uppercase tracking-wider flex items-center gap-2">📡 Inject Event</h3>
              <select
                value={selectedEvent}
                onChange={(e) => setSelectedEvent(e.target.value)}
                className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-2.5 text-sm text-gray-100 mb-4 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/50 focus:outline-none transition-all cursor-pointer"
              >
                {EVENT_TYPES.map((e) => (
                  <option key={e} value={e}>{e}</option>
                ))}
              </select>
              <button
                onClick={injectEvent}
                disabled={eventLoading}
                className="w-full bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 shadow-lg shadow-blue-500/20 text-white text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] cursor-pointer font-medium disabled:opacity-50 disabled:hover:scale-100"
              >
                {eventLoading ? "Sending..." : "Send Event"}
              </button>
            </div>

            {/* Extra Instructions */}
            <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl p-6 shadow-2xl">
              <h3 className="text-sm font-semibold text-purple-300 mb-4 uppercase tracking-wider flex items-center gap-2">📝 Add Instructions</h3>
              <textarea
                value={instruction}
                onChange={(e) => setInstruction(e.target.value)}
                className="w-full bg-black/20 border border-white/10 rounded-xl px-4 py-3 text-sm text-gray-100 h-24 resize-none mb-4 focus:border-purple-500 focus:ring-2 focus:ring-purple-500/50 focus:outline-none transition-all"
                placeholder="e.g. Escalate immediately if shipment is delayed"
              />
              <button
                onClick={addInstruction}
                disabled={instrLoading}
                className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 shadow-lg shadow-purple-500/20 text-white text-sm py-2.5 rounded-xl transition-all hover:scale-[1.02] cursor-pointer font-medium disabled:opacity-50 disabled:hover:scale-100"
              >
                {instrLoading ? "Adding..." : "Add Instruction"}
              </button>
            </div>

            {/* Run Info */}
            <div className="bg-white/5 backdrop-blur-md border border-white/10 rounded-2xl p-6 shadow-2xl">
              <h3 className="text-sm font-semibold text-gray-400 mb-3 uppercase tracking-wider flex items-center gap-2">ℹ️ Run Info</h3>
              <div className="text-sm text-gray-400 space-y-2">
                <p><span className="text-gray-500">Supervisor:</span> <span className="text-gray-200 font-medium">{run.supervisors?.name || "—"}</span></p>
                <p><span className="text-gray-500">Created:</span> <span className="text-gray-200">{new Date(run.created_at).toLocaleString()}</span></p>
                <p><span className="text-gray-500">Workflow:</span> <span className="text-gray-200 font-mono text-xs">{run.temporal_workflow_id?.slice(0, 20)}...</span></p>
              </div>
            </div>
          </div>
        </div>

        {/* Final Summary */}
        {run.final_summary && (
          <div className="mt-8 relative overflow-hidden bg-white/5 backdrop-blur-xl border border-indigo-500/30 rounded-2xl p-8 shadow-[0_0_40px_rgba(99,102,241,0.15)]">
            <div className="absolute top-0 right-0 w-64 h-64 bg-indigo-500/10 rounded-full blur-[80px]" />
            <h2 className="text-2xl font-bold mb-6 bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent relative z-10">
              📊 Final Summary
            </h2>
            <p className="text-gray-300 mb-4">{run.final_summary.summary}</p>

            {run.final_summary.actions_taken?.length > 0 && (
              <div className="mb-4">
                <h4 className="text-sm font-semibold text-gray-400 mb-2">Actions Taken</h4>
                {run.final_summary.actions_taken.map((a: any, i: number) => (
                  <div key={i} className="text-sm text-gray-400 ml-4">• {a.action}: {a.reason}</div>
                ))}
              </div>
            )}

            {run.final_summary.key_learnings?.length > 0 && (
              <div className="mb-4">
                <h4 className="text-sm font-semibold text-gray-400 mb-2">Key Learnings</h4>
                {run.final_summary.key_learnings.map((l: string, i: number) => (
                  <div key={i} className="text-sm text-gray-400 ml-4">• {l}</div>
                ))}
              </div>
            )}

            {run.final_summary.recommendations?.length > 0 && (
              <div>
                <h4 className="text-sm font-semibold text-gray-400 mb-2">Recommendations</h4>
                {run.final_summary.recommendations.map((r: string, i: number) => (
                  <div key={i} className="text-sm text-gray-400 ml-4">• {r}</div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
