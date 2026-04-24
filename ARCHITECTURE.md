# SentinelFlow: Architecture Note

## High-Level Design
SentinelFlow is a Proof of Concept (POC) for long-running, autonomous AI workflows, specifically tailored for e-commerce order supervision. The core philosophy is **Durable Execution**, ensuring that an AI agent can pause, sleep for days or weeks, and wake up securely without losing context, even across server restarts.

## System Architecture

```mermaid
graph TD
    Client[Next.js Frontend] -->|REST API Requests| API[FastAPI Backend]
    API -->|Read/Write Data| DB[(Supabase PostgreSQL)]
    API -->|Start/Signal Workflows| Temporal[Temporal Server]
    Temporal <-->|Dispatch Tasks / Return Results| Worker[Temporal Python Worker]
    Worker -->|Log Activities| DB
    Worker <-->|Prompts & Tool Calling| LLM{Groq / Gemini LLM}
    
    classDef frontend fill:#3b82f6,stroke:#1d4ed8,stroke-width:2px,color:#fff;
    classDef backend fill:#10b981,stroke:#047857,stroke-width:2px,color:#fff;
    classDef db fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:#fff;
    classDef infra fill:#6366f1,stroke:#4338ca,stroke-width:2px,color:#fff;
    classDef ai fill:#8b5cf6,stroke:#6d28d9,stroke-width:2px,color:#fff;

    class Client frontend;
    class API backend;
    class Worker backend;
    class DB db;
    class Temporal infra;
    class LLM ai;
```

### Components
1. **Temporal (Orchestration Engine):** The backbone of the system. Temporal manages the stateful, un-killable workflows. It handles scheduling (sleep/wake timers) and signal routing (receiving external events asynchronously).
2. **FastAPI (Backend API):** Acts as the bridge between the frontend user interface, the PostgreSQL database, and the Temporal cluster. It triggers workflows and sends signals based on user actions.
3. **Next.js (Frontend):** A React-based interface allowing users to create supervisor personas, inject real-time events, add instructions, and monitor live execution timelines.
4. **Supabase (PostgreSQL):** Stores supervisor configurations, run states, and an append-only `activity_log`.
5. **Groq / Gemini (LLM Agent Engine):** The "brain". Rather than hardcoded business logic, the system passes the order context, a compressed memory string, recent events, and available tools to the LLM. The LLM autonomously determines the next action.

## Agent Orchestration Workflow

The following sequence demonstrates how Durable Execution allows the agent to handle real-world asynchronous events without consuming constant compute resources.

```mermaid
sequenceDiagram
    participant API as FastAPI
    participant Temp as Temporal Server
    participant Worker as Python Worker
    participant LLM as Agent (LLM)
    participant DB as Supabase DB

    API->>Temp: Start Workflow(Order Context)
    Temp->>Worker: Dispatch Initial Run
    Worker->>LLM: Prompt: Analyze Order
    LLM-->>Worker: Tool Call: set_sleep_duration(60m)
    Worker->>Temp: Command: Sleep for 60m
    
    Note over Temp: 😴 Workflow is durable but inactive. No CPU used.
    
    API->>Temp: ⚡ Signal: "payment_failed" event
    Temp-->>Worker: Wake Workflow (Interrupt Sleep)
    Worker->>LLM: Prompt: Handle "payment_failed"
    LLM-->>Worker: Tool Call: message_customer()
    Worker->>DB: Log Action
    LLM-->>Worker: Tool Call: update_memory()
    Worker->>DB: Save compressed memory state
    LLM-->>Worker: Tool Call: set_sleep_duration(24h)
    Worker->>Temp: Command: Sleep for 24h
```

## Key Architectural Decisions
- **Event-Driven Wakeups:** Instead of polling, the system uses Temporal Signals. When an event occurs (e.g., `payment_failed`), a signal is sent to the sleeping workflow, instantly waking the agent.
- **Pre-Classification:** To save LLM costs, a lightweight `classifier.py` intercepts incoming events. It uses deterministic rules to decide if an event is important enough to wake the LLM (e.g., ignoring 'item_scanned', but waking on 'delivery_failed').
- **Memory Compression:** The agent has a `handle_update_memory` tool. Instead of sending the entire potentially massive history to the LLM on every wake cycle, the agent continually compresses its context into a short summary string stored in the workflow state.
- **Tool-Based Execution:** The LLM does not execute code directly. It returns structured JSON requesting tool usage (e.g., `message_customer()`), which the Python runtime executes safely.
- **Graceful Degradation:** The runtime attempts to use high-speed models (Groq) first, falling back to Gemini if rate limits or errors occur.
