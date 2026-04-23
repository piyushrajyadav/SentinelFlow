"""
OrderSupervisorWorkflow — one instance runs per order.

STATE MACHINE:
  ACTIVE → running agent
  SLEEPING → wait_condition with timeout
  INTERRUPTED → paused, ignores timer, wakes on resume signal
  TERMINAL → workflow ends, generates final summary
"""

import asyncio
from datetime import timedelta
from typing import Optional
import dataclasses

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from activities.agent_activities import AgentActivityInput, run_agent_activity, generate_final_summary_activity
    from agent.classifier import classify_event


@dataclasses.dataclass
class WorkflowInput:
    run_id: str
    order_id: str
    supervisor_id: str
    order_context: dict
    base_instruction: str
    wake_aggressiveness: str = "normal"


TERMINAL_EVENTS = {"delivered", "order_cancelled", "refund_completed"}


@workflow.defn
class OrderSupervisorWorkflow:

    def __init__(self):
        self.pending_signals: list = []
        self.extra_instructions: list = []
        self.memory_summary: str = ""
        self.next_wakeup_minutes: int = 60
        self.is_interrupted: bool = False
        self.is_terminal: bool = False
        self.wake_guidance: str = ""
        self.run_id: str = ""
        self.order_id: str = ""
        self.base_instruction: str = ""
        self.wake_aggressiveness: str = "normal"
        self.order_context: dict = {}
        self.supervisor_id: str = ""

    @workflow.signal
    def receive_event(self, event: dict):
        """Called when an order event arrives (payment_failed, etc.)"""
        self.pending_signals.append(event)

    @workflow.signal
    def add_instruction(self, instruction: str):
        """Called when user adds extra instructions to a live run"""
        self.extra_instructions.append(instruction)
        # Also wake the agent so it sees the new instruction
        self.pending_signals.append({"type": "instruction_added", "data": {"text": instruction}})

    @workflow.signal
    def interrupt(self):
        """Pause the workflow — agent won't run until resume"""
        self.is_interrupted = True

    @workflow.signal
    def resume(self):
        """Resume after interrupt"""
        self.is_interrupted = False

    @workflow.signal
    def terminate_run(self):
        """Manually end the workflow"""
        self.is_terminal = True

    @workflow.run
    async def run(self, input: WorkflowInput) -> dict:
        # Store input in state
        self.run_id = input.run_id
        self.order_id = input.order_id
        self.supervisor_id = input.supervisor_id
        self.order_context = input.order_context
        self.base_instruction = input.base_instruction
        self.wake_aggressiveness = input.wake_aggressiveness

        # Trigger 1: Run agent on workflow start
        await self._run_agent("workflow_start")

        # Main sleep/wake loop
        while not self.is_terminal:
            # Sleep until: timer fires OR a signal arrives OR terminated
            try:
                await workflow.wait_condition(
                    lambda: len(self.pending_signals) > 0 or self.is_terminal,
                    timeout=timedelta(minutes=self.next_wakeup_minutes)
                )
            except asyncio.TimeoutError:
                # Trigger 3: Scheduled wake-up
                if not self.is_interrupted and not self.is_terminal:
                    await self._run_agent("scheduled_wakeup")
                continue

            # Process pending signals
            if self.is_terminal:
                break

            if self.is_interrupted:
                # Still clear signals but don't run agent
                self.pending_signals.clear()
                continue

            # Process signals
            signals_to_process = self.pending_signals.copy()
            self.pending_signals.clear()

            # Check for terminal events first
            for signal in signals_to_process:
                if signal.get("type") in TERMINAL_EVENTS:
                    self.is_terminal = True
                    break

            # Trigger 2: Signal-based wake
            if not self.is_terminal:
                # Classify: should we wake the main agent?
                should_wake = any(
                    classify_event(s, self.wake_aggressiveness, self.wake_guidance)
                    for s in signals_to_process
                )
                if should_wake:
                    trigger_event = signals_to_process[-1]  # most recent
                    await self._run_agent(
                        f"signal:{trigger_event.get('type', 'unknown')}",
                        recent_events=signals_to_process
                    )

        # Generate final summary
        final_summary = await self._generate_final_summary()
        return final_summary

    async def _run_agent(self, trigger_reason: str, recent_events: list = None):
        """Execute the LLM agent as a Temporal activity."""
        activity_input = AgentActivityInput(
            run_id=self.run_id,
            order_id=self.order_id,
            order_context=self.order_context,
            base_instruction=self.base_instruction,
            extra_instructions=self.extra_instructions.copy(),
            memory_summary=self.memory_summary,
            trigger_reason=trigger_reason,
            recent_events=recent_events or [],
            wake_aggressiveness=self.wake_aggressiveness,
            wake_guidance=self.wake_guidance,
        )

        result = await workflow.execute_activity(
            run_agent_activity,
            activity_input,
            start_to_close_timeout=timedelta(minutes=5),
            retry_policy=RetryPolicy(maximum_attempts=2)
        )

        # Update workflow state from agent result
        if result.get("sleep_minutes"):
            self.next_wakeup_minutes = result["sleep_minutes"]
        if result.get("memory_update"):
            self.memory_summary = result["memory_update"]
        if result.get("wake_guidance"):
            self.wake_guidance = result["wake_guidance"]

    async def _generate_final_summary(self) -> dict:
        """Generate end-of-run summary as a Temporal activity."""
        result = await workflow.execute_activity(
            generate_final_summary_activity,
            {
                "run_id": self.run_id,
                "order_id": self.order_id,
                "memory_summary": self.memory_summary,
            },
            start_to_close_timeout=timedelta(minutes=3),
            retry_policy=RetryPolicy(maximum_attempts=2)
        )
        return result
