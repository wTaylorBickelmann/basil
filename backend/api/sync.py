from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime
from pydantic import BaseModel

from database import get_db
from models import Operation, OperationSource, OperationType

router = APIRouter(prefix="/sync")


class SyncPushRequest(BaseModel):
    ops: List[Dict[str, Any]]
    device_id: str


class SyncPushResponse(BaseModel):
    ack_ts: str
    status: str


@router.post("/push", response_model=SyncPushResponse)
async def sync_push(request: SyncPushRequest, db: Session = Depends(get_db)):
    """
    Receive operations from client and update server shadow copy.

    This endpoint:
    1. Stores operations in the operation log
    2. Applies operations to server data models
    3. Returns acknowledgment timestamp
    """
    try:
        # Store operations
        for op_data in request.ops:
            op = Operation(
                op_id=op_data["op_id"],
                ts=datetime.fromisoformat(op_data["ts"]),
                source=OperationSource(op_data["source"]),
                type=OperationType(op_data["type"]),
                payload=op_data["payload"]
            )
            db.add(op)

        db.commit()

        # TODO: Apply operations to data models
        # For v1, we're just logging them

        return SyncPushResponse(
            ack_ts=datetime.utcnow().isoformat(),
            status="success"
        )

    except Exception as e:
        return SyncPushResponse(
            ack_ts=datetime.utcnow().isoformat(),
            status=f"error: {str(e)}"
        )


@router.get("/snapshot")
async def get_snapshot(db: Session = Depends(get_db)):
    """
    Get full data snapshot (for recovery/debugging).

    Returns all non-deleted entities.
    """
    # TODO: Implement snapshot retrieval
    # For v1, return empty snapshot
    return {
        "tasks": [],
        "projects": [],
        "goals": [],
        "habits": [],
        "events": [],
        "blocks": [],
        "profile": None
    }
