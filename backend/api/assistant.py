from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime

from services import AssistantService

router = APIRouter(prefix="/assistant")
assistant_service = AssistantService()


class AssistantTurnRequest(BaseModel):
    message: str
    context_snapshot: Optional[Dict[str, Any]] = None
    now: Optional[str] = None
    timezone: str = "UTC"


class AssistantTurnResponse(BaseModel):
    reply_text: str
    ops: List[Dict[str, Any]]
    summary: str


@router.post("/turn", response_model=AssistantTurnResponse)
async def assistant_turn(request: AssistantTurnRequest):
    """
    Process a user message through the AI assistant.

    Returns:
        - Natural language response
        - List of operations to apply
        - Summary of changes
    """
    try:
        result = await assistant_service.process_turn(
            message=request.message,
            context_snapshot=request.context_snapshot,
            timezone=request.timezone,
            now=request.now
        )

        return AssistantTurnResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
