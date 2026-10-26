# How Smartes AI works

## The big picture

```
 ESTATE                         CLOUD                                   SMARTES
┌──────────────┐  RTSP   ┌──────────────────────────────────────┐   ┌──────────────────┐
│ Hikvision /  │ ──────► │  apps/ai  (Python, one GPU server)   │   │ Smartes backend  │
│ Dahua / any  │         │                                      │◄──│ GET /api/ai/config│
│ RTSP camera  │         │  per camera thread:                  │   │  estates, cameras,│
└──────────────┘         │   read 5 fps → YOLO → track IDs      │   │  zones, people    │
                         │   → pose → face → 5 rules            │   │                  │
                         │                                      │   │                  │
                         │  alert queue:                        │   │                  │
                         │   Claude check → upload snapshots    │──►│ POST /api/ai/alerts│
                         │   + clip → sign → post               │   │  → push to guards │
                         └──────────────────────────────────────┘   │  → guard dashboard│
                                                                    └──────────────────┘
```

The AI service never stores who lives where. It asks the Smartes backend every
60 seconds: *which estates, which cameras, which zones, which enrolled people?*
and adjusts itself (starts new cameras, stops removed ones, updates faces).

## One frame, step by step

File: [apps/ai/src/pipeline.py](../apps/ai/src/pipeline.py)

1. **Read** — [vision/frame_reader.py](../apps/ai/src/vision/frame_reader.py)
   pulls frames from the camera at 5 fps and reconnects if the stream drops.
2. **Detect** — [vision/detector.py](../apps/ai/src/vision/detector.py) runs
   YOLOv8n and keeps people, cars and motorcycles.
3. **Track** — [vision/tracker.py](../apps/ai/src/vision/tracker.py) gives each
   person a stable ID while they're in view (ByteTrack) and reads body
   keypoints (hips, wrists) for the fence and car-door rules.
4. **Identify** — [faces/](../apps/ai/src/faces/) about once a second per person:
   find the face, compare with enrolled faces, vote. See
   [face-recognition.md](face-recognition.md).
5. **Remember** — every observation becomes a `TrackPoint` (position as a
   fraction of the frame, keypoints, identity). Five minutes are kept.
6. **Judge** — each rule in [behaviours/](../apps/ai/src/behaviours/) looks at the
   history. Same alert type on the same camera is muted for 2 minutes.

## One alert, step by step

File: [apps/ai/src/orchestrator.py](../apps/ai/src/orchestrator.py)

1. Pick 4 snapshots from the last frames and a short clip.
2. **Claude double-check** ([llm/claude_check.py](../apps/ai/src/llm/claude_check.py)):
   `confirm` / `dismiss` / `unsure` + one sentence for the guard. Told to judge
   actions only, never appearance. If Claude is down the alert still goes out.
3. Upload snapshots and clip ([storage/](../apps/ai/src/storage/)).
4. Sign the JSON with HMAC-SHA256 ([auth/hmac.py](../apps/ai/src/auth/hmac.py)) and
   `POST /api/ai/alerts`.

### Alert payload

```json
{
  "alertId": "uuid",
  "estateId": "est_1", "cameraId": "cam_gate",
  "behaviour": "LOITERING", "severity": "MEDIUM",
  "detectedAt": "2026-10-23T22:41:00+00:00",
  "zone": "car park",
  "person": {"category": "RESIDENT", "personId": "p_12", "name": "Ada Obi", "matchScore": 0.52},
  "description": "A man has been standing by the parked cars for two minutes.",
  "aiCheck": {"verdict": "confirm", "confidence": 0.8},
  "snapshots": ["https://.../1.jpg", "..."],
  "clip": "https://.../clip.mp4"
}
```

`person.category` is one of `RESIDENT`, `STAFF`, `UNKNOWN`, `UNVERIFIED`.

### Config the backend must return

```json
{
  "estates": [{
    "estateId": "est_1",
    "nightHours": {"from": "22:00", "to": "05:30"},
    "people": [{"personId": "p_12", "name": "Ada Obi", "category": "RESIDENT",
                "photoUrls": ["https://smartes/.../ada.jpg"]}],
    "cameras": [{
      "cameraId": "cam_gate", "name": "Main gate",
      "streamUrl": "rtsp://user:pass@host:554/Streams/Channels/101",
      "faceRecognition": true,
      "zones": [{"type": "FENCE|PARKING|RESTRICTED|LOITER", "name": "Back wall",
                 "points": [[0.1, 0.2], [0.9, 0.2], [0.9, 0.3]]}]
    }]
  }]
}
```

Zone points are fractions of the image (0 to 1), so they survive resolution changes.

## Security between the services

| Call | Protection |
|---|---|
| AI → `GET /api/ai/config`, photo downloads | `x-ai-key` header |
| AI → `POST /api/ai/alerts` | `x-ai-key` + `x-ai-signature` (HMAC-SHA256 of the body with `HMAC_SECRET`) |

## Running in the cloud: what to know

The AI runs on a cloud GPU server, so each estate's camera streams must reach it.
Estate NVRs sit behind a home/office router, so you need one of:

- **Port forward** RTSP on the estate router (simplest, least secure — only with
  strong camera passwords and an IP allow-list).
- **VPN** (WireGuard/Tailscale) from a small box at the estate to the server. Recommended.
- **Relay** box at the estate pushing streams out (what Nazim's empty `infra/relay`
  folder was planned for).

Bandwidth: use the camera's **sub-stream** (Hikvision channel `102`, ~0.5 Mbps)
for behaviour detection where faces aren't needed, and the **main stream**
(`101`, 2–6 Mbps) for gate/entrance cameras that do face recognition. Nigerian
estate upload links are often the bottleneck — measure before promising a
camera count.

## Licensing to keep in mind

- **Ultralytics YOLO is AGPL-3.0.** Running it in a paid cloud service may
  oblige you to publish your source, or buy an Ultralytics Enterprise licence.
  The detector is behind `BaseDetector` so it can be swapped (e.g. RT-DETR, Apache 2.0).
- Face models (OpenCV YuNet + SFace) are Apache 2.0 — fine for commercial use.
