from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import supabase
from temporal_client import get_temporal_client
from workflows.order_supervisor import OrderSupervisorWorkflow, WorkflowInput
from config import settings
import uuid

router = APIRouter()


class RunCreate(BaseModel):
    supervisor_id: str
    order_id: str
    order_context: dict = {}


class EventInject(BaseModel):
    type: str
    data: dict = {}


class InstructionAdd(BaseModel):
    instruction: str


@router.post("/runs")
async def create_run(body: RunCreate):
    # Get supervisor config
    sup = supabase.table("supervisors").select("*").eq("id", body.supervisor_id).execute()
    if not sup.data:
        raise HTTPException(404, "Supervisor not found")
    supervisor = sup.data[0]

    run_id = str(uuid.uuid4())
    workflow_id = f"order-{body.order_id}-{run_id[:8]}"

    # Create DB record first
    run = supabase.table("runs").insert({
        "id": run_id,
        "supervisor_id": body.supervisor_id,
        "order_id": body.order_id,
        "order_context": body.order_context,
        "status": "active",
        "temporal_workflow_id": workflow_id,
    }).execute().data[0]

    # Start Temporal workflow
    client = await get_temporal_client()
    await client.start_workflow(
        OrderSupervisorWorkflow.run,
        WorkflowInput(
            run_id=run_id,
            order_id=body.order_id,
            supervisor_id=body.supervisor_id,
            order_context=body.order_context,
            base_instruction=supervisor["base_instruction"],
            wake_aggressiveness=supervisor.get("wake_aggressiveness", "normal"),
        ),
        id=workflow_id,
        task_queue=settings.temporal_task_queue,
    )

    return run


@router.get("/runs")
def list_runs():
    result = supabase.table("runs").select("*, supervisors(name)").order("created_at", desc=True).execute()
    return result.data


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    run = supabase.table("runs").select("*, supervisors(name)").eq("id", run_id).execute()
    if not run.data:
        raise HTTPException(404, "Run not found")

    activities = supabase.table("activity_log").select("*").eq("run_id", run_id).order("created_at").execute()

    return {
        **run.data[0],
        "activity_log": activities.data
    }


@router.post("/runs/{run_id}/events")
async def inject_event(run_id: str, body: EventInject):
    run = supabase.table("runs").select("temporal_workflow_id").eq("id", run_id).execute()
    if not run.data:
        raise HTTPException(404, "Run not found")

    # Log to DB
    supabase.table("activity_log").insert({
        "run_id": run_id,
        "type": "event",
        "payload": {"type": body.type, "data": body.data}
    }).execute()

    # Signal Temporal workflow
    client = await get_temporal_client()
    handle = client.get_workflow_handle(run.data[0]["temporal_workflow_id"])
    await handle.signal(OrderSupervisorWorkflow.receive_event, {"type": body.type, "data": body.data})

    return {"status": "event_sent"}


@router.post("/runs/{run_id}/instructions")
async def add_instruction(run_id: str, body: InstructionAdd):
    run = supabase.table("runs").select("temporal_workflow_id").eq("id", run_id).execute()
    if not run.data:
        raise HTTPException(404, "Run not found")

    supabase.table("activity_log").insert({
        "run_id": run_id,
        "type": "instruction",
        "payload": {"text": body.instruction}
    }).execute()

    client = await get_temporal_client()
    handle = client.get_workflow_handle(run.data[0]["temporal_workflow_id"])
    await handle.signal(OrderSupervisorWorkflow.add_instruction, body.instruction)

    return {"status": "instruction_added"}


@router.post("/runs/{run_id}/interrupt")
async def interrupt_run(run_id: str):
    run = supabase.table("runs").select("temporal_workflow_id").eq("id", run_id).execute()
    if not run.data:
        raise HTTPException(404)
    supabase.table("runs").update({"status": "interrupted", "is_interrupted": True}).eq("id", run_id).execute()
    client = await get_temporal_client()
    handle = client.get_workflow_handle(run.data[0]["temporal_workflow_id"])
    await handle.signal(OrderSupervisorWorkflow.interrupt)
    return {"status": "interrupted"}


@router.post("/runs/{run_id}/resume")
async def resume_run(run_id: str):
    run = supabase.table("runs").select("temporal_workflow_id").eq("id", run_id).execute()
    if not run.data:
        raise HTTPException(404)
    supabase.table("runs").update({"status": "active", "is_interrupted": False}).eq("id", run_id).execute()
    client = await get_temporal_client()
    handle = client.get_workflow_handle(run.data[0]["temporal_workflow_id"])
    await handle.signal(OrderSupervisorWorkflow.resume)
    return {"status": "resumed"}


@router.post("/runs/{run_id}/terminate")
async def terminate_run(run_id: str):
    run = supabase.table("runs").select("temporal_workflow_id").eq("id", run_id).execute()
    if not run.data:
        raise HTTPException(404)
    supabase.table("runs").update({"status": "terminated"}).eq("id", run_id).execute()
    client = await get_temporal_client()
    handle = client.get_workflow_handle(run.data[0]["temporal_workflow_id"])
    await handle.signal(OrderSupervisorWorkflow.terminate_run)
    return {"status": "terminated"}


@router.delete("/runs/{run_id}")
async def delete_run(run_id: str):
    run = supabase.table("runs").select("status", "temporal_workflow_id").eq("id", run_id).execute()
    if not run.data:
        raise HTTPException(404, "Run not found")
    
    # Try to terminate the temporal workflow if it's active
    status = run.data[0].get("status")
    if status in ["active", "interrupted"]:
        try:
            client = await get_temporal_client()
            handle = client.get_workflow_handle(run.data[0]["temporal_workflow_id"])
            await handle.terminate(reason="Deleted via UI")
        except Exception as e:
            print(f"Warning: Failed to terminate temporal workflow: {e}")
            
    try:
        # Delete activity log first to avoid foreign key errors (if no cascade)
        supabase.table("activity_log").delete().eq("run_id", run_id).execute()
        # Delete run
        supabase.table("runs").delete().eq("id", run_id).execute()
        return {"status": "deleted"}
    except Exception as e:
        raise HTTPException(400, f"Delete failed: {str(e)}")
