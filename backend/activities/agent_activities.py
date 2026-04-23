import dataclasses
from temporalio import activity
from agent.runtime import run_agent, generate_final_summary


@dataclasses.dataclass
class AgentActivityInput:
    run_id: str
    order_id: str
    order_context: dict
    base_instruction: str
    extra_instructions: list
    memory_summary: str
    trigger_reason: str
    recent_events: list
    wake_aggressiveness: str
    wake_guidance: str


@activity.defn
async def run_agent_activity(input: AgentActivityInput) -> dict:
    """Runs the LLM agent. Called by the workflow."""
    state = dataclasses.asdict(input)
    result = await run_agent(state)
    return result


@activity.defn
async def generate_final_summary_activity(state: dict) -> dict:
    """Generates the final run summary. Called when workflow ends."""
    return await generate_final_summary(state)
