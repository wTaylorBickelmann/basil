from fastapi import APIRouter, File, UploadFile, HTTPException, Form
from pydantic import BaseModel
from typing import Optional

from services import STTService

router = APIRouter(prefix="/stt")
stt_service = STTService()


class STTResponse(BaseModel):
    transcript: str
    confidence: Optional[float] = None
    error: Optional[str] = None


@router.post("/", response_model=STTResponse)
async def speech_to_text(
    audio: UploadFile = File(...),
    mime_type: str = Form(default="audio/mp4")
):
    """
    Transcribe audio to text.

    Accepts audio file upload (typically MP4/AAC from iOS Safari).
    """
    try:
        audio_data = await audio.read()

        result = await stt_service.transcribe(audio_data, mime_type)

        return STTResponse(**result)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
