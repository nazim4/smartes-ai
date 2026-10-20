"""Tiny FastAPI mock of the two Smartes AI endpoints for testing."""
from __future__ import annotations
import hmac as _hmac
import json
from fastapi import FastAPI, Header, HTTPException, Request
from ..auth.hmac import sign
from ..config import settings

app = FastAPI(title="Smartes estate app (mock)")
ALERTS_RECEIVED: list[dict] = []

def _require_key(x_ai_key: str) -> None:
    if x_ai_key != settings.ai_key:
        raise HTTPException(status_code=401, detail="bad ai key")

@app.get("/api/ai/config")
def get_config(x_ai_key: str = Header(...)):
    _require_key(x_ai_key)
    return {
        "estates": [{
            "estateId": "est_demo",
            "name": "Demo Estate",
            "nightHours": {"from": "22:00", "to": "05:30"},
            "cameras": [{
                "cameraId": "cam_demo",
                "name": "Front gate",
                "streamUrl": "rtsp://127.0.0.1:8554/cam_demo",
                "zones": [{"type": "LOITER", "name": "gate", "points": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]}],
            }],
        }]
    }

@app.post("/api/ai/alerts")
async def post_alert(request: Request, x_ai_key: str = Header(...), x_ai_signature: str = Header(...)):
    _require_key(x_ai_key)
    body = await request.body()
    expected = sign(body)
    if not _hmac.compare_digest(expected, x_ai_signature):
        raise HTTPException(status_code=401, detail="bad signature")
    payload = json.loads(body)
    ALERTS_RECEIVED.append(payload)
    return {"ok": True, "received": payload.get("alertId")}

@app.get("/_debug/alerts")
def list_alerts():
    return {"count": len(ALERTS_RECEIVED), "alerts": ALERTS_RECEIVED}