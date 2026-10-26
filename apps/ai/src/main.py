"""
Smartes AI service — FastAPI entrypoint.

Run locally:
    uvicorn src.main:app --reload --port 8000

Health check:
    curl http://localhost:8000/health
"""

from __future__ import annotations

import asyncio
import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from . import __version__
from .config import settings


# --- logging -----------------------------------------------------------------

logging.basicConfig(
    level=settings.log_level.upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("smartes-ai")


# --- lifecycle ---------------------------------------------------------------

STARTED_AT: float = 0.0


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown hooks."""
    global STARTED_AT
    STARTED_AT = time.time()

    log.info("Smartes AI service starting")
    log.info("  env:               %s", settings.app_env)
    log.info("  estate app URL:    %s", settings.estate_app_url)
    log.info("  frame rate:        %s fps", settings.frame_rate)
    log.info("  config poll:       %ss", settings.config_poll_seconds)
    log.info("  face recognition:  %s", settings.face_recognition)

    from .orchestrator import PipelineManager

    app.state.pipeline = PipelineManager(settings)
    await app.state.pipeline.start()

    yield

    if app.state.pipeline is not None:
        await app.state.pipeline.stop()
    log.info("Smartes AI service stopped")


# --- app ---------------------------------------------------------------------

app = FastAPI(
    title="Smartes AI",
    description="AI security camera add-on for the Smartes estate app.",
    version=__version__,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tightened later when we know the frontend origin
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- local file serving (dev / pilot) ---------------------------------------

if settings.storage_driver.lower() == "local":
    from fastapi.staticfiles import StaticFiles

    _files_dir = settings.storage_path
    _files_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/files", StaticFiles(directory=str(_files_dir)), name="files")


# --- health ---

class HealthResponse(BaseModel):
    ok: bool
    version: str
    env: str
    uptime_s: int
    cameras: int


@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health() -> HealthResponse:
    """
    Liveness + readiness. Returns 200 whenever the process is up.
    The `cameras` field is 0 until Phase 1 wires up the pipeline.
    """
    camera_count = 0
    pipeline = getattr(app.state, "pipeline", None)
    if pipeline is not None and hasattr(pipeline, "camera_count"):
        camera_count = pipeline.camera_count()

    return HealthResponse(
        ok=True,
        version=__version__,
        env=settings.app_env,
        uptime_s=int(time.time() - STARTED_AT) if STARTED_AT else 0,
        cameras=camera_count,
    )


# --- live view ---------------------------------------------------------------
# Camera footage is sensitive: these endpoints only answer requests from this
# machine. In production the Smartes app proxies them for logged-in guards.

LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}
LIVE_FPS = 5


def _require_local(request: Request) -> None:
    host = request.client.host if request.client else ""
    if host not in LOCAL_HOSTS:
        raise HTTPException(status_code=403, detail="live view is local-only")


def _pipeline():
    pipeline = getattr(app.state, "pipeline", None)
    if pipeline is None:
        raise HTTPException(status_code=503, detail="pipeline not running")
    return pipeline


@app.get("/cameras", tags=["live"])
def list_cameras(request: Request) -> dict:
    _require_local(request)
    return {"cameras": _pipeline().camera_ids()}


@app.get("/cameras/{camera_id}/snapshot.jpg", tags=["live"])
def camera_snapshot(camera_id: str, request: Request) -> Response:
    """Latest frame with detection boxes and identity labels."""
    _require_local(request)
    jpeg = _pipeline().live_jpeg(camera_id)
    if jpeg is None:
        raise HTTPException(status_code=404, detail="no frame yet for this camera")
    return Response(content=jpeg, media_type="image/jpeg")


@app.get("/cameras/{camera_id}/live", tags=["live"])
async def camera_live(camera_id: str, request: Request) -> StreamingResponse:
    """MJPEG stream: open it in an <img> tag or straight in the browser."""
    _require_local(request)
    pipeline = _pipeline()

    async def frames():
        last = None
        while not await request.is_disconnected():
            jpeg = await asyncio.to_thread(pipeline.live_jpeg, camera_id)
            if jpeg is not None and jpeg is not last:
                last = jpeg
                yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
            await asyncio.sleep(1 / LIVE_FPS)

    return StreamingResponse(
        frames(), media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.get("/", tags=["meta"])
def root() -> dict:
    """Root route — helpful when someone opens the service in a browser."""
    return {
        "service": "smartes-ai",
        "version": __version__,
        "docs": "/docs",
        "health": "/health",
        "cameras": "/cameras",
    }