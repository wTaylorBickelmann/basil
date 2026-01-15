from .health import router as health_router
from .sync import router as sync_router
from .assistant import router as assistant_router
from .stt import router as stt_router
from .push import router as push_router
from .voice import router as voice_router

__all__ = [
    "health_router",
    "sync_router",
    "assistant_router",
    "stt_router",
    "push_router",
    "voice_router",
]
