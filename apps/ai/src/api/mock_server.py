"""
Tiny FastAPI mock of the Smartes estate app, for demos and local dev.

Plays the part of the real Smartes backend:
  - GET  /api/ai/config   one demo estate, one camera, enrolled people
  - POST /api/ai/alerts   receives alerts (checks key + HMAC signature)
  - GET  /                live guard dashboard

Run (from apps/ai):
    uvicorn src.api.mock_server:app --port 3000

Demo settings (in apps/ai/.env):
    DEMO_STREAM_URL   camera to watch, e.g. your Hikvision:
                      rtsp://admin:PASSWORD@192.168.1.64:554/Streams/Channels/101
    DEMO_NIGHT_FROM   night start, default 22:00
    DEMO_NIGHT_TO     night end,   default 05:30
                      (set 00:00 -> 23:59 to demo night rules in daytime)

Enrolled people: put photos in apps/ai/data/demo_people/
    resident/Ada Obi.jpg
    staff/Musa Guard.jpg
The file name (without extension) is the person's name. One clear,
front-facing photo per person is enough; add more files named
"Ada Obi 2.jpg" etc. if you like.
"""

from __future__ import annotations

import hmac as _hmac
import json
import os
import re
from pathlib import Path

from dotenv import dotenv_values
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

from ..auth.hmac import sign
from ..config import AI_ROOT, settings

# Read demo values without copying the whole .env into os.environ
_demo_env = {**dotenv_values(AI_ROOT / ".env"), **os.environ}

DEMO_STREAM_URL = _demo_env.get("DEMO_STREAM_URL") or "rtsp://127.0.0.1:8554/cam_demo"
DEMO_NIGHT_FROM = _demo_env.get("DEMO_NIGHT_FROM") or "22:00"
DEMO_NIGHT_TO = _demo_env.get("DEMO_NIGHT_TO") or "05:30"
DEMO_AI_URL = (_demo_env.get("DEMO_AI_URL") or "http://localhost:8000").rstrip("/")
DEMO_CAMERA_ID = "cam_demo"
PEOPLE_DIR = AI_ROOT / "data" / "demo_people"
PHOTO_EXTS = {".jpg", ".jpeg", ".png"}
CATEGORIES = {"resident": "RESIDENT", "staff": "STAFF"}

app = FastAPI(title="Smartes estate app (mock)")
ALERTS_RECEIVED: list[dict] = []


def _require_key(x_ai_key: str) -> None:
    if x_ai_key != settings.ai_key:
        raise HTTPException(status_code=401, detail="bad ai key")


def _demo_people() -> list[dict]:
    """Group photos by person: 'Ada Obi.jpg' and 'Ada Obi 2.jpg' are one person."""
    people: dict[str, dict] = {}
    for folder, category in CATEGORIES.items():
        d = PEOPLE_DIR / folder
        if not d.is_dir():
            continue
        for photo in sorted(d.iterdir()):
            if photo.suffix.lower() not in PHOTO_EXTS:
                continue
            name = re.sub(r"\s+\d+$", "", photo.stem).strip()
            pid = f"{folder}_{name.lower().replace(' ', '_')}"
            person = people.setdefault(pid, {
                "personId": pid,
                "name": name,
                "category": category,
                "photoUrls": [],
            })
            person["photoUrls"].append(f"/api/ai/people-photos/{folder}/{photo.name}")
    return list(people.values())


@app.get("/api/ai/config")
def get_config(x_ai_key: str = Header(...)):
    _require_key(x_ai_key)
    return {
        "estates": [{
            "estateId": "est_demo",
            "name": "Demo Estate",
            "nightHours": {"from": DEMO_NIGHT_FROM, "to": DEMO_NIGHT_TO},
            "people": _demo_people(),
            "cameras": [{
                "cameraId": DEMO_CAMERA_ID,
                "name": "Front gate",
                "streamUrl": DEMO_STREAM_URL,
                "faceRecognition": True,
                "zones": [{"type": "LOITER", "name": "gate", "points": [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]}],
            }],
        }]
    }


@app.get("/api/ai/people-photos/{folder}/{filename}")
def people_photo(folder: str, filename: str, x_ai_key: str = Header(...)):
    _require_key(x_ai_key)
    if folder not in CATEGORIES:
        raise HTTPException(status_code=404)
    path = (PEOPLE_DIR / folder / filename).resolve()
    if path.parent != (PEOPLE_DIR / folder).resolve() or not path.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(path)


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


@app.get("/", response_class=HTMLResponse)
def dashboard():
    live_url = f"{DEMO_AI_URL}/cameras/{DEMO_CAMERA_ID}/live"
    return _DASHBOARD_HTML.replace("__LIVE_URL__", live_url)


_DASHBOARD_HTML = """
    <html>
      <head>
        <title>Smartes Security Dashboard</title>
        <style>
          body { font-family: sans-serif; background: #1a1a1a; color: #eee; padding: 20px; }
          .alert { background: #2a2a2a; border-left: 5px solid #ff4444; padding: 15px; margin-bottom: 20px; border-radius: 5px; }
          .alert.MEDIUM { border-left-color: #ffaa00; }
          .snapshots img { width: 200px; margin-right: 10px; border-radius: 4px; }
          .badge { background: #ff4444; color: white; padding: 2px 6px; border-radius: 3px; font-size: 12px; }
          .MEDIUM .badge { background: #ffaa00; color: #111; }
          .person { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 13px; background: #444; }
          .person.UNKNOWN { background: #aa2222; }
          .person.RESIDENT { background: #227744; }
          .person.STAFF { background: #225599; }
          .live { background: #2a2a2a; padding: 15px; border-radius: 5px; margin-bottom: 30px; max-width: 1000px; }
          .live img { width: 100%; border-radius: 4px; background: #000; min-height: 200px; }
          .live h2 { margin-top: 0; }
          .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: #e33; margin-right: 6px; }
          .legend span { margin-right: 14px; font-size: 13px; }
          #live-status { color: #aaa; font-size: 13px; }
        </style>
      </head>
      <body>
        <div class="live">
          <h2><span class="dot"></span>Live — Front gate</h2>
          <img id="live" src="__LIVE_URL__" alt="live camera"
               onerror="document.getElementById('live-status').textContent='No live picture: is the AI service running on port 8000?'">
          <p class="legend">
            <span class="person RESIDENT">RESIDENT</span>
            <span class="person STAFF">STAFF</span>
            <span class="person UNKNOWN">UNKNOWN</span>
            <span class="person">UNVERIFIED</span>
            <span id="live-status"></span>
          </p>
        </div>
        <h1>Security Alerts</h1>
        <div id="alerts">Waiting for alerts...</div>
        <script>
          const esc = (s) => String(s ?? '').replace(/[&<>"']/g,
            c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
          const who = (p) => !p ? '' :
            `<span class="person ${esc(p.category)}">${esc(p.category)}${p.name ? ': ' + esc(p.name) : ''}</span>`;
          setInterval(async () => {
            const res = await fetch('/_debug/alerts');
            const data = await res.json();
            if (data.count === 0) return;
            const html = data.alerts.reverse().map(a => `
              <div class="alert ${esc(a.severity)}">
                <h2><span class="badge">${esc(a.severity)}</span> ${esc(a.behaviour)} - ${esc(a.cameraId)} ${who(a.person)}</h2>
                <p><strong>${esc(a.detectedAt)}</strong></p>
                <p><em>"${esc(a.description)}"</em></p>
                <div class="snapshots">
                  ${a.snapshots.map(url => `<a href="${esc(url)}" target="_blank"><img src="${esc(url)}"></a>`).join('')}
                </div>
                ${a.clip ? `<p><a href="${esc(a.clip)}" target="_blank" style="color:#00bbff">▶ Watch Video Clip</a></p>` : ''}
              </div>
            `).join('');
            document.getElementById('alerts').innerHTML = html;
          }, 2000);
        </script>
      </body>
    </html>
"""
