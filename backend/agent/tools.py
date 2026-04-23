"""
Tool execution — when the LLM calls a tool, these functions handle it.
All tools write to activity_log in Supabase. No real external calls needed.
"""
from database import supabase
from datetime import datetime, timezone


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "message_customer",
            "description": "Send a message to the customer about their order status or issue",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {
                        "type": "string",
                        "description": "The message to send to the customer. Be clear and empathetic."
                    },
                    "urgency": {
                        "type": "string",
                        "enum": ["low", "normal", "high"],
                        "description": "How urgently the customer needs this message"
                    }
                },
                "required": ["message"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "message_fulfillment_team",
            "description": "Alert the fulfillment team about an order packaging or processing issue",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {"type": "string", "description": "Alert message for the team"},
                    "order_id": {"type": "string", "description": "The order ID in question"},
                    "priority": {
                        "type": "string",
                        "enum": ["normal", "urgent"],
                        "description": "Priority level of this alert"
                    }
                },
                "required": ["message", "order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "message_payments_team",
            "description": "Alert the payments team about a payment failure, retry, or refund",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {"type": "string"},
                    "order_id": {"type": "string"},
                    "issue_type": {
                        "type": "string",
                        "enum": ["payment_failed", "refund_needed", "chargeback", "other"]
                    }
                },
                "required": ["message", "order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "message_logistics_team",
            "description": "Alert the logistics team about a shipment, delivery, or tracking issue",
            "parameters": {
                "type": "object",
                "properties": {
                    "message": {"type": "string"},
                    "order_id": {"type": "string"},
                    "issue_type": {
                        "type": "string",
                        "enum": ["shipment_delayed", "delivery_failed", "tracking_lost", "other"]
                    }
                },
                "required": ["message", "order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_internal_note",
            "description": "Create an internal note about a decision, observation, or action taken",
            "parameters": {
                "type": "object",
                "properties": {
                    "note": {"type": "string", "description": "The internal note content"},
                    "category": {
                        "type": "string",
                        "enum": ["observation", "decision", "action_taken", "escalation", "other"]
                    }
                },
                "required": ["note"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_sleep_duration",
            "description": "Set how many minutes the supervisor should sleep before next scheduled check",
            "parameters": {
                "type": "object",
                "properties": {
                    "minutes": {
                        "type": "integer",
                        "description": "Minutes to sleep. Min: 5. Max: 480 (8 hours).",
                        "minimum": 5,
                        "maximum": 480
                    },
                    "reason": {
                        "type": "string",
                        "description": "Why this sleep duration was chosen"
                    }
                },
                "required": ["minutes"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "update_memory",
            "description": "Update the compact memory summary with current order state",
            "parameters": {
                "type": "object",
                "properties": {
                    "summary": {
                        "type": "string",
                        "description": "New compact summary (max 200 words) of the order state"
                    }
                },
                "required": ["summary"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "record_reasoning",
            "description": "Record your reasoning about the current situation and decision",
            "parameters": {
                "type": "object",
                "properties": {
                    "reasoning": {
                        "type": "string",
                        "description": "Your analysis of the situation and why you took (or didn't take) action"
                    },
                    "wake_guidance": {
                        "type": "string",
                        "description": "Optional: Guidance for future event classification for this order."
                    }
                },
                "required": ["reasoning"]
            }
        }
    }
]


async def execute_tool(tool_name: str, tool_args: dict, run_id: str) -> dict:
    """Dispatch tool call to the right handler."""
    handlers = {
        "message_customer": handle_message_customer,
        "message_fulfillment_team": handle_message_team,
        "message_payments_team": handle_message_team,
        "message_logistics_team": handle_message_team,
        "create_internal_note": handle_internal_note,
        "set_sleep_duration": handle_set_sleep,
        "update_memory": handle_update_memory,
        "record_reasoning": handle_record_reasoning,
    }
    handler = handlers.get(tool_name)
    if not handler:
        return {"error": f"Unknown tool: {tool_name}"}
    return await handler(tool_args, run_id, tool_name)


async def _log_activity(run_id: str, activity_type: str, payload: dict):
    """Write an activity record to Supabase."""
    supabase.table("activity_log").insert({
        "run_id": run_id,
        "type": activity_type,
        "payload": payload,
    }).execute()


async def handle_message_customer(args: dict, run_id: str, tool_name: str) -> dict:
    await _log_activity(run_id, "action", {
        "tool": tool_name,
        "recipient": "customer",
        "message": args.get("message"),
        "urgency": args.get("urgency", "normal"),
    })
    return {"status": "sent", "recipient": "customer"}


async def handle_message_team(args: dict, run_id: str, tool_name: str) -> dict:
    team = tool_name.replace("message_", "").replace("_team", "")
    await _log_activity(run_id, "action", {
        "tool": tool_name,
        "recipient": team,
        "message": args.get("message"),
        "priority": args.get("priority", "normal"),
        "issue_type": args.get("issue_type", "other"),
    })
    return {"status": "sent", "recipient": team}


async def handle_internal_note(args: dict, run_id: str, tool_name: str) -> dict:
    await _log_activity(run_id, "action", {
        "tool": tool_name,
        "note": args.get("note"),
        "category": args.get("category", "observation"),
    })
    return {"status": "logged"}


async def handle_set_sleep(args: dict, run_id: str, tool_name: str) -> dict:
    minutes = args.get("minutes", 60)
    await _log_activity(run_id, "sleep", {
        "minutes": minutes,
        "reason": args.get("reason", ""),
    })
    return {"sleep_minutes": minutes}


async def handle_update_memory(args: dict, run_id: str, tool_name: str) -> dict:
    summary = args.get("summary", "")
    # Also update the runs table
    supabase.table("runs").update({
        "memory_summary": summary,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }).eq("id", run_id).execute()
    return {"memory_update": summary}


async def handle_record_reasoning(args: dict, run_id: str, tool_name: str) -> dict:
    await _log_activity(run_id, "reasoning", {
        "reasoning": args.get("reasoning"),
        "wake_guidance": args.get("wake_guidance", ""),
    })
    return {"wake_guidance": args.get("wake_guidance", "")}
