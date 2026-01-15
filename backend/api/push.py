from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, Any
from uuid import uuid4

from database import get_db
from models import PushSubscription

router = APIRouter(prefix="/push")


class SubscribeRequest(BaseModel):
    device_id: str
    subscription: Dict[str, Any]


class SubscribeResponse(BaseModel):
    status: str
    subscription_id: str


@router.post("/subscribe", response_model=SubscribeResponse)
async def subscribe(request: SubscribeRequest, db: Session = Depends(get_db)):
    """
    Register or update a Web Push subscription.

    Stores the subscription for sending notifications.
    """
    try:
        # Check if subscription exists for this device
        existing = db.query(PushSubscription).filter_by(device_id=request.device_id).first()

        if existing:
            existing.subscription = request.subscription
            subscription_id = existing.id
        else:
            sub = PushSubscription(
                id=str(uuid4()),
                device_id=request.device_id,
                subscription=request.subscription
            )
            db.add(sub)
            subscription_id = sub.id

        db.commit()

        return SubscribeResponse(
            status="success",
            subscription_id=subscription_id
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/unsubscribe")
async def unsubscribe(device_id: str, db: Session = Depends(get_db)):
    """Unsubscribe from push notifications."""
    try:
        db.query(PushSubscription).filter_by(device_id=device_id).delete()
        db.commit()
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/test")
async def test_push(device_id: str, db: Session = Depends(get_db)):
    """
    Send a test push notification.

    Useful for verifying the push setup works.
    """
    try:
        subscription = db.query(PushSubscription).filter_by(device_id=device_id).first()

        if not subscription:
            raise HTTPException(status_code=404, detail="Subscription not found")

        # TODO: Implement actual push sending with pywebpush
        # For now, just return success

        return {
            "status": "success",
            "message": "Test notification sent (implementation pending)"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
