"""Tiny FastAPI mock of the Smartes AI endpoints + visual dashboard."""
from __future__ import annotations
import hmac as _hmac
import json
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from ..auth.hmac import sign
from ..config import settings

app = FastAPI(title="Smartes estate app (mock)")
ALERTS_RECEIVED: list[dict] = []

def _require_key(x_ai_key: str) -> None:
    if x_ai_key != settings.ai_key:
        raise HTTPException(status_code=401, detail="bad ai key")

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return """
    <html>
      <head>
        <title>Smartes Security Dashboard</title>
        <style>
          body { font-family: sans-serif; background: #1a1a1a; color: #eee; padding: 20px; }
          .alert { background: #2a2a2a; border-left: 5px solid #ff4444; padding: 15px; margin-bottom: 20px; border-radius: 5px; }
          .snapshots img { width: 200px; margin-right: 10px; border-radius: 4px; }
          .badge { background: #ff4444; color: white; padding: 2px 6px; border-radius: 3px; font-size: 12px; }
        </style>
      </head>
      <body>
        <h1>Security Alerts</h1>
        <div id="alerts">Waiting for alerts...</div>
        <script>
          setInterval(async () => {
            const res = await fetch('/_debug/alerts');
            const data = await res.json();
            if (data.count === 0) return;
            
            const html = data.alerts.reverse().map(a => `
              <div class="alert">
                <h2><span class="badge">${a.severity}</span> ${a.behaviour} - ${a.cameraId}</h2>
                <p><strong>${a.detectedAt}</strong></p>
                <p><em>"${a.description}"</em></p>
                <div class="snapshots">
                  ${a.snapshots.map(url => `<a href="${url}" target="_blank"><img src="${url}"></a>`).join('')}
                </div>
                ${a.clip ? `<p><a href="${a.clip}" target="_blank" style="color:#00bbff">▶ Watch Video Clip</a></p>` : ''}
              </div>
            `).join('');
            document.getElementById('alerts').innerHTML = html;
          }, 2000);
        </script>
      </body>
    </html>
    """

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
                "streamUrl": "tests/fixtures/recorded/demo_real_footage.mp4",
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