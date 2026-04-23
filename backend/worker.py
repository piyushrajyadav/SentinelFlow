"""
Temporal worker — polls task queue and executes workflows/activities.
Run this as a separate process: python worker.py
"""
import asyncio
from temporalio.client import Client
from temporalio.worker import Worker
from config import settings
from workflows.order_supervisor import OrderSupervisorWorkflow
from activities.agent_activities import run_agent_activity, generate_final_summary_activity


async def main():
    client = await Client.connect(settings.temporal_host)
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[OrderSupervisorWorkflow],
        activities=[run_agent_activity, generate_final_summary_activity],
    )
    print(f"Worker started. Polling: {settings.temporal_task_queue}")
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
