from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from database import supabase

router = APIRouter()


class SupervisorCreate(BaseModel):
    name: str
    base_instruction: str
    wake_aggressiveness: str = "normal"
    model_preference: str = "groq"


class SupervisorUpdate(BaseModel):
    name: Optional[str] = None
    base_instruction: Optional[str] = None
    wake_aggressiveness: Optional[str] = None
    model_preference: Optional[str] = None


@router.post("/supervisors")
def create_supervisor(body: SupervisorCreate):
    result = supabase.table("supervisors").insert(body.dict()).execute()
    return result.data[0]


@router.get("/supervisors")
def list_supervisors():
    result = supabase.table("supervisors").select("*").order("created_at", desc=True).execute()
    return result.data


@router.get("/supervisors/{supervisor_id}")
def get_supervisor(supervisor_id: str):
    result = supabase.table("supervisors").select("*").eq("id", supervisor_id).execute()
    if not result.data:
        raise HTTPException(404, "Supervisor not found")
    return result.data[0]


@router.put("/supervisors/{supervisor_id}")
def update_supervisor(supervisor_id: str, body: SupervisorUpdate):
    update_data = {k: v for k, v in body.dict().items() if v is not None}
    if not update_data:
        return {"status": "no update needed"}
    try:
        result = supabase.table("supervisors").update(update_data).eq("id", supervisor_id).execute()
        if not result.data:
            raise HTTPException(404, "Supervisor not found")
        return result.data[0]
    except Exception as e:
        raise HTTPException(400, f"Update failed: {str(e)}")


@router.delete("/supervisors/{supervisor_id}")
def delete_supervisor(supervisor_id: str):
    try:
        # Check if any runs exist first to give a better error message
        runs = supabase.table("runs").select("id").eq("supervisor_id", supervisor_id).limit(1).execute()
        if runs.data:
            raise HTTPException(400, "Cannot delete supervisor: There are runs associated with this supervisor. Please delete the runs first.")
        
        supabase.table("supervisors").delete().eq("id", supervisor_id).execute()
        return {"status": "deleted"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Delete failed: {str(e)}")
