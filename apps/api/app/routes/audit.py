from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.agents.orchestrator import audit_app

router = APIRouter()

class AuditRequest(BaseModel):
    department: str
    law_id: Optional[str] = None

@router.post("/run")
async def run_audit(request: AuditRequest):
    """
    POST /v1/audit/run
    Directly initiates the LangGraph Agentic pipeline for a specific department's SOPs.
    """
    try:
        # Construct initial clean state
        initial_state = {
            "department": request.department,
            "law_id": request.law_id,
            "law_delta": "",
            "law_title": "",
            "law_section": "",
            "relevant_sops": [],
            "drift_detected": False,
            "drift_details": [],
            "proposed_updates": []
        }
        
        # Invoke LangGraph AI Orchestration
        final_state = audit_app.invoke(initial_state)
        
        return {
            "status": "success",
            "department": final_state["department"],
            "law_context": {
                "title": final_state["law_title"],
                "section": final_state["law_section"]
            },
            "drift_detected": final_state["drift_detected"],
            "drift_details": final_state["drift_details"],
            "proposed_updates": final_state["proposed_updates"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
