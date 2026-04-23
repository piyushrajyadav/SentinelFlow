# 🏗️ Architecture Note & Project Report

This document serves as the architectural overview and project report for the **Order Supervisor POC**, directly mapping the implemented system to the assignment requirements.

## 1. Overview & Objective
The goal of this project was to build a Proof of Concept (POC) for a long-running AI supervisor that oversees a single e-commerce order from creation until completion. 

To achieve this, the system provisions **one long-running Temporal workflow per order**. This ensures **durable execution**—meaning the AI can safely "sleep" for days or weeks without consuming continuous compute resources, and will reliably wake up when an event occurs or a scheduled timer fires, even if the server restarts.

---

## 2. Technology Stack Used
The stack was chosen to strictly align with the assignment's required stack:
*   **Frontend:** Next.js with App Router & Tailwind CSS. Provides the UI for configuration, run monitoring, event injection, and timeline inspection.
*   **Backend:** Python 3 with FastAPI. Acts as the REST API gateway connecting the frontend to Temporal and the database.
*   **Orchestration:** Temporal (Python SDK `temporalio`). Handles the durable, long-running state machine, timers, and signal routing.
*   **Persistence:** Supabase (PostgreSQL). Stores supervisor configs, order runs, and a unified `activity_log` for all events, reasoning, and actions.
*   **LLM Orchestration:** Groq (`llama-3.3-70b-versatile`) as the primary fast inference engine, with a fallback to Google Gemini (`gemini-1.5-flash`), orchestrated via native Python function calling.

---

## 3. How the System Works (The Core Loop)

The architecture is built around an event-driven wake/sleep cycle to prevent the AI from running in a tight, expensive loop.

### A. Workflow Initialization
When an order is created via the UI, FastAPI inserts a `run` record into Supabase and starts an `OrderSupervisorWorkflow` in Temporal. 
The workflow immediately triggers the **Agent Runtime** for its first execution, where it assesses the initial order context, updates its memory, and goes to sleep.

### B. Event-Driven Wake & Sleep Behavior
The Temporal workflow relies on `workflow.wait_condition` to pause execution. It waits for either:
1.  **A Scheduled Timeout:** The duration (e.g., 60 mins) previously set by the LLM agent.
2.  **Incoming Signals:** Events (e.g., `payment_failed`) or manual instructions injected via the FastAPI endpoints.

When a signal arrives, a **lightweight classifier** (`classifier.py`) evaluates it against the supervisor's `wake_aggressiveness` setting (Aggressive, Normal, Conservative). 
*   If the event is routine (e.g., `shipment_created` on normal aggressiveness), the event is queued, and the workflow stays asleep.
*   If the event requires attention (e.g., `payment_failed`), the workflow immediately interrupts its sleep and wakes the main LLM agent.

### C. Agent Runtime & Tools
When the agent wakes, it receives a prompt containing the order context, its compact `memory_summary`, and the `recent_events` that woke it up. 
The agent reasons about the situation and executes business actions using predefined **Tools**:
*   `message_fulfillment_team`, `message_payments_team`, `message_logistics_team`, `message_customer`, `create_internal_note`.
*   *Runtime Controls:* `set_sleep_duration`, `update_memory`, `record_reasoning`.

All tool executions, events, and sleep cycles are appended to a single PostgreSQL `activity_log` table, which powers the live timeline in the UI.

### D. Workflow Completion & End-of-Run Output
The workflow does not end on an AI whim. It terminates only when explicit lifecycle rules are met (e.g., a terminal event like `delivered` or manual termination from the UI). 
Upon termination, a final Temporal activity (`generate_final_summary_activity`) runs. It reads the entire `activity_log` and generates a structured JSON report containing a summary, actions taken, key learnings, and future recommendations.

---

## 4. API Endpoints Built

The FastAPI backend strictly follows the suggested API design from the assignment prompt:

*   `POST /api/supervisors`: Create a new supervisor template.
*   `GET /api/supervisors`: List all supervisors.
*   `GET /api/supervisors/{id}`: Get supervisor details.
*   `POST /api/runs`: Start a new Temporal workflow run for an order.
*   `GET /api/runs`: List all active and completed runs.
*   `GET /api/runs/{run_id}`: Fetch run details, memory summary, and the full activity log timeline.
*   `POST /api/runs/{run_id}/events`: Inject an event signal into the workflow.
*   `POST /api/runs/{run_id}/instructions`: Inject manual run-specific instructions into the workflow.
*   `POST /api/runs/{run_id}/interrupt`: Signal the workflow to pause agent execution.
*   `POST /api/runs/{run_id}/resume`: Signal the workflow to resume.
*   `POST /api/runs/{run_id}/terminate`: Signal the workflow to terminate and generate the final output.

---

## 5. Mapping to Acceptance Criteria

This POC successfully fulfills **100% of the assignment requirements**, including the "Good-to-Have" features:

| Assignment Requirement | Implementation Status |
| :--- | :--- |
| **One Temporal workflow started per order** | ✅ Implemented via `OrderSupervisorWorkflow`. |
| **Order events sent as signals** | ✅ Implemented via `receive_event` workflow signal. |
| **Agent wakes on start, signal, and schedule** | ✅ Implemented via `wait_condition` and timeout handling. |
| **Agent can sleep and wake later** | ✅ Implemented via the `set_sleep_duration` LLM tool. |
| **Agent can execute required business actions** | ✅ Implemented via 5 required LLM function calls. |
| **Actions stored as activity records** | ✅ Implemented via the `activity_log` Supabase table. |
| **UI shows event history and action history** | ✅ Implemented in the Next.js `runs/[id]` Timeline view. |
| **Run stores timeline and compact memory** | ✅ Implemented via `update_memory` tool and DB persistence. |
| **UI can inject events and instructions** | ✅ Implemented in the right-hand panel of the Run detail UI. |
| **Produces final summary with learnings/feedback**| ✅ Implemented via `generate_final_summary_activity`. |
| *Good-to-have: Agent-generated wake-up guidance* | ✅ Implemented via `wake_guidance` parameter in reasoning tool. |
| *Good-to-have: Multiple supervisor templates* | ✅ Implemented via the `/supervisors` configuration UI. |
| *Good-to-have: Unknown-event escalation* | ✅ Implemented via the lightweight classifier and aggressiveness modifier. |
