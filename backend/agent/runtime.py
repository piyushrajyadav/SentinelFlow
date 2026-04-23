"""
LLM agent runner — calls Groq with fallback to Gemini.
"""
import json
from groq import Groq
import google.generativeai as genai
from config import settings
from agent.tools import execute_tool, TOOL_DEFINITIONS
from agent.prompts import AGENT_SYSTEM_PROMPT, build_agent_user_prompt, build_final_summary_prompt


async def run_agent(state: dict) -> dict:
    """
    Main agent entry point.
    Builds prompt, calls LLM, executes tool calls, returns result.
    """
    user_prompt = build_agent_user_prompt(state)

    # Call LLM
    tool_calls = await call_llm_with_tools(
        AGENT_SYSTEM_PROMPT,
        user_prompt,
        TOOL_DEFINITIONS
    )

    # Execute tool calls
    result = {"sleep_minutes": 60, "memory_update": None, "wake_guidance": None}

    for tool_call in tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        tool_result = await execute_tool(tool_name, tool_args, state["run_id"])

        # Extract runtime control results
        if "sleep_minutes" in tool_result:
            result["sleep_minutes"] = tool_result["sleep_minutes"]
        if "memory_update" in tool_result:
            result["memory_update"] = tool_result["memory_update"]
        if "wake_guidance" in tool_result:
            result["wake_guidance"] = tool_result["wake_guidance"]

    return result


async def call_llm_with_tools(system_prompt: str, user_prompt: str, tools: list) -> list:
    """Try Groq first, fall back to Gemini on failure."""
    try:
        return await _call_groq(system_prompt, user_prompt, tools)
    except Exception as e:
        print(f"[LLM] Groq failed ({e}), trying Gemini fallback...")
        try:
            return await _call_gemini(system_prompt, user_prompt, tools)
        except Exception as e2:
            print(f"[LLM] Gemini also failed ({e2}). Returning default sleep.")
            return []  # Return empty — workflow will sleep with default duration


async def _call_groq(system_prompt: str, user_prompt: str, tools: list) -> list:
    client = Groq(api_key=settings.groq_api_key)
    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        tools=tools,
        tool_choice="auto",
        max_tokens=2000,
        temperature=0.3,
    )

    tool_calls = []
    for choice in response.choices:
        if choice.message.tool_calls:
            for tc in choice.message.tool_calls:
                tool_calls.append({
                    "name": tc.function.name,
                    "args": json.loads(tc.function.arguments)
                })
    return tool_calls


async def _call_gemini(system_prompt: str, user_prompt: str, tools: list) -> list:
    """Gemini fallback — uses text-based tool calling."""
    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel(
        model_name="gemini-1.5-flash",
        system_instruction=system_prompt
    )
    # Simplified: ask Gemini to return JSON with tool calls
    prompt = f"""{user_prompt}

Respond with a JSON array of tool calls. Each item: {{"name": "tool_name", "args": {{...}}}}
Include set_sleep_duration and record_reasoning at minimum.
Return ONLY the JSON array, nothing else.
"""
    response = model.generate_content(prompt)
    text = response.text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


async def generate_final_summary(state: dict) -> dict:
    """Generate end-of-run summary."""
    from database import supabase

    # Get full activity log
    activities = supabase.table("activity_log")\
        .select("*")\
        .eq("run_id", state["run_id"])\
        .order("created_at")\
        .execute()

    state["activity_log"] = activities.data
    prompt = build_final_summary_prompt(state)

    try:
        client = Groq(api_key=settings.groq_api_key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.3,
        )
        text = response.choices[0].message.content
        # Strip markdown if present
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        summary = json.loads(text.strip())
    except Exception:
        summary = {
            "summary": f"Order {state['order_id']} completed.",
            "actions_taken": [],
            "key_learnings": [],
            "recommendations": [],
        }

    # Save to runs table
    supabase.table("runs").update({
        "final_summary": summary,
        "status": "completed",
    }).eq("id", state["run_id"]).execute()

    return summary
