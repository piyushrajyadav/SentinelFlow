"""
All LLM prompts used by the Order Supervisor agent.
"""


AGENT_SYSTEM_PROMPT = """You are an intelligent order supervisor agent. Your job is to monitor an order's 
lifecycle, decide when to take action, and when to wait.

You have access to these business actions (tools):
- message_customer: Send a message to the customer about their order
- message_fulfillment_team: Alert the fulfillment team about an issue
- message_payments_team: Alert the payments team about a payment issue  
- message_logistics_team: Alert the logistics team about a shipment issue
- create_internal_note: Log an internal note about a decision or observation

You also have these runtime controls:
- set_sleep_duration: Set how many minutes to sleep before next check
- update_memory: Update your compact memory summary
- record_reasoning: Log your reasoning about what happened and what you decided

RULES:
1. Do NOT take action unless clearly necessary. Routine events (order created, payment 
   confirmed, shipment created) usually do NOT need intervention.
2. DO take immediate action for: payment failures, refund requests, customer messages, 
   shipment delays over 24 hours.
3. Always update your memory summary with the most important current state.
4. Always set a sleep duration — never leave it unset.
5. Sleep duration guidelines:
   - After a critical event: 15-30 minutes
   - Normal check-in: 60-120 minutes  
   - Order progressing normally: 240-480 minutes
6. Be concise in messages. No fluff. State the problem and action clearly.
7. Record your reasoning every time you run, even if you took no action.
"""


def format_recent_events(events: list) -> str:
    """Format events list for the prompt."""
    if not events:
        return "No recent events."
    lines = []
    for e in events:
        event_type = e.get("type", "unknown")
        event_data = e.get("data", {})
        lines.append(f"- [{event_type}] {event_data}")
    return "\n".join(lines)


def format_activity_log(activities: list) -> str:
    """Format activity log for final summary prompt."""
    if not activities:
        return "No activity recorded."
    lines = []
    for a in activities:
        ts = a.get("created_at", "")
        atype = a.get("type", "")
        payload = a.get("payload", {})
        lines.append(f"[{ts}] {atype}: {payload}")
    return "\n".join(lines)


def build_agent_user_prompt(state: dict) -> str:
    return f"""## ORDER CONTEXT
Order ID: {state['order_id']}
Customer: {state['order_context'].get('customer_name', 'Unknown')}
Items: {state['order_context'].get('items', [])}
Total: {state['order_context'].get('total_amount', 'Unknown')}
Created: {state['order_context'].get('created_at', 'Unknown')}

## SUPERVISOR INSTRUCTIONS
{state['base_instruction']}

## EXTRA RUN-SPECIFIC INSTRUCTIONS
{chr(10).join(state.get('extra_instructions', [])) or 'None'}

## MEMORY SUMMARY (compact history)
{state.get('memory_summary') or 'No memory yet — this is the first run.'}

## RECENT EVENTS (last 10)
{format_recent_events(state.get('recent_events', []))}

## CURRENT TRIGGER
Why you were woken up: {state.get('trigger_reason', 'workflow_start')}

## WAKE AGGRESSIVENESS SETTING
{state.get('wake_aggressiveness', 'normal')} — This controls how proactively you should act.
- aggressive: Act on almost any issue, prefer to over-communicate
- normal: Act on clear problems, skip routine events
- conservative: Only act on critical issues, minimize interruptions

---

Based on the above, decide:
1. Should you take any business actions? (Call tools if yes)
2. Update your memory summary with current state
3. Record your reasoning
4. Set how long to sleep (in minutes)

Think step by step before calling tools.
"""


def build_final_summary_prompt(state: dict) -> str:
    return f"""You are reviewing a completed order supervision run. Generate a structured final report.

## ORDER
Order ID: {state['order_id']}

## MEMORY SUMMARY
{state.get('memory_summary', 'No summary available')}

## FULL ACTIVITY LOG
{format_activity_log(state.get('activity_log', []))}

---

Generate a final report in this EXACT JSON format (no markdown, pure JSON):
{{
  "summary": "2-3 sentence overview of what happened with this order",
  "actions_taken": [
    {{"action": "action_name", "reason": "why it was taken", "outcome": "what happened"}}
  ],
  "key_learnings": [
    "Learning 1: What this order taught us about the process",
    "Learning 2: ..."
  ],
  "recommendations": [
    "Recommendation 1: What should be done differently next time",
    "Recommendation 2: ..."
  ],
  "performance_score": 7,
  "performance_notes": "Brief note on how well the supervisor handled this order"
}}
"""
