import os
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from database import init_db
from api import (
    health_router,
    sync_router,
    assistant_router,
    stt_router,
    push_router,
    voice_router
)

load_dotenv()

# Initialize database
init_db()

# Create FastAPI app
app = FastAPI(
    title="Basil API",
    description="Personal AI Scheduler PWA Backend",
    version="1.0.0"
)

# CORS configuration for PWA
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Auth middleware
AUTH_SECRET = os.getenv("AUTH_SECRET")


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """Simple bearer token authentication."""

    # Skip auth for health check, OPTIONS requests (CORS preflight), and WebSocket endpoints
    if request.url.path == "/health" or request.method == "OPTIONS" or request.url.path.startswith("/voice/"):
        return await call_next(request)

    # Check authorization header
    auth_header = request.headers.get("Authorization")

    if not auth_header or not auth_header.startswith("Bearer "):
        return JSONResponse(
            status_code=401,
            content={"detail": "Missing or invalid authorization header"}
        )

    token = auth_header.replace("Bearer ", "")

    if token != AUTH_SECRET:
        return JSONResponse(
            status_code=401,
            content={"detail": "Invalid token"}
        )

    return await call_next(request)


# Register routers
app.include_router(health_router)
app.include_router(sync_router)
app.include_router(assistant_router)
app.include_router(stt_router)
app.include_router(push_router)
app.include_router(voice_router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Basil API",
        "version": "1.0.0",
        "status": "running"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
