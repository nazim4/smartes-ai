# Demo with a Hikvision camera

A laptop and one camera on the same network. No database, no Smartes app:
the **mock estate app** plays the backend and shows a live guard dashboard.

## 1. Set up the AI service (once)

```powershell
cd apps\ai
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

## 2. Find the camera's RTSP address

Hikvision format:

```
rtsp://USERNAME:PASSWORD@CAMERA_IP:554/Streams/Channels/101   ← main stream (use for faces)
rtsp://USERNAME:PASSWORD@CAMERA_IP:554/Streams/Channels/102   ← sub stream (lighter)
```

- Find the camera IP with Hikvision **SADP** tool, or in your router's device list.
- If the camera is on an NVR, channel 1 is `101`, channel 2 is `201`, etc.,
  and use the NVR's IP.
- RTSP must be enabled (camera web page → Configuration → Network → Advanced → Integration Protocol).
- If the password has special characters like `@` or `#`, URL-encode them (`@` → `%40`).

Check it works before involving the AI:

```powershell
python tools/vision_smoke_test.py --source "rtsp://admin:PASS@192.168.1.64:554/Streams/Channels/101" --frames 50 --save check.mp4
```

Open `check.mp4`: people and cars should have boxes and IDs.

## 3. Edit `apps\ai\.env`

```ini
DEMO_STREAM_URL=rtsp://admin:PASS@192.168.1.64:554/Streams/Channels/101
ANTHROPIC_API_KEY=sk-ant-...        # your key, for the Claude double-check
FACE_RECOGNITION=true
# To show the night-time rules during a daytime demo:
DEMO_NIGHT_FROM=00:00
DEMO_NIGHT_TO=23:59
```

## 4. Enrol some faces

Put clear front-facing photos here (create the folders):

```
apps\ai\data\demo_people\resident\Ada Obi.jpg
apps\ai\data\demo_people\staff\Musa Guard.jpg
```

File name = person's name. `apps\ai\data\` is git-ignored, so photos are never committed.

## 5. Run it (two terminals, venv activated in both)

```powershell
# Terminal 1 — mock Smartes backend + guard dashboard
uvicorn src.api.mock_server:app --port 3000

# Terminal 2 — the AI service
uvicorn src.main:app --port 8000
```

The first start downloads the YOLO and face models (~45 MB).

- Guard dashboard: **http://localhost:3000**. Live camera at the top (boxes and
  RESIDENT / STAFF / UNKNOWN labels drawn on), alerts underneath.
- Live feed on its own: http://localhost:8000/cameras/cam_demo/live (local-only)
- AI health: http://localhost:8000/health (should say `"cameras": 1`)

## 6. What to show

| Do this | Expect |
|---|---|
| An enrolled person stands in view 45s (night hours) or 90s (day) | `LOITERING` — `RESIDENT: Ada Obi` |
| Someone **not** enrolled faces the camera (night hours set as above) | `UNKNOWN_PERSON_NIGHT` within a few seconds |
| An unknown person loiters | `LOITERING` — `UNKNOWN` |

The demo camera uses one zone covering the whole picture (type `LOITER`). To
demo fence or restricted-area rules, edit the `zones` in
[apps/ai/src/api/mock_server.py](../apps/ai/src/api/mock_server.py) — points are
fractions of the frame (0,0 top-left → 1,1 bottom-right).

## Troubleshooting

| Problem | Fix |
|---|---|
| `/health` says `cameras: 0` | Mock server not running on port 3000, or `AI_KEY` differs. |
| Camera never connects | Wrong RTSP URL/password; test it in VLC (Media → Open Network Stream). |
| Very slow (1–2 fps) | Normal on a laptop CPU. A NVIDIA GPU gives the full 5 fps. |
| Always `UNVERIFIED` | Face too small/far; move closer, use main stream `101`, better light. |
| Resident shows as `UNKNOWN` | Better enrolment photos, or add a second photo `Ada Obi 2.jpg`. |
| Same alert doesn't repeat | Expected: each alert type is muted for 2 minutes per camera. |
