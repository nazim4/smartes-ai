# Smartes AI — security cameras that watch for you

An add-on for **SmartES Estate** (estate.smartes.com.ng). Most estate CCTV in
Nigeria is only useful *after* something happens: someone has to sit and
watch, or go back through the footage. Smartes AI watches every camera
continuously and tells the guards when something needs attention:

- **Who is it?** Faces are matched against residents and staff the estate
  admin has enrolled → `RESIDENT`, `STAFF`, `UNKNOWN`, or `UNVERIFIED`
  (face not seen clearly yet).
- **What are they doing?** Five behaviour rules:

  | Alert | Severity | Fires when |
  |---|---|---|
  | `FENCE_CLIMB` | HIGH | Hips above the fence line, or crossing it |
  | `RESTRICTED_AREA_NIGHT` | HIGH | In a restricted zone ≥ 2s at night |
  | `LOITERING` | MEDIUM | Staying in one area 90s (day) / 45s (night) |
  | `CAR_DOOR_CHECKING` | MEDIUM | Stopping at 2+ parked cars, hand near each |
  | `UNKNOWN_PERSON_NIGHT` | MEDIUM | An unrecognised face inside the estate at night |

- **Is it real?** Claude looks at the snapshots, confirms or dismisses, and
  writes one plain sentence for the guard.
- **Tell the guard.** The alert (who, what, where, snapshots, short clip) is
  sent to the Smartes app → push notification + guard dashboard.

Known people are *not* exempt: a resident climbing a fence still raises
`FENCE_CLIMB`, the alert just says who it was.

## What's in this repo

```
smartes-ai/
├── apps/
│   ├── ai/                  ← THE PRODUCT. Python service: cameras in, alerts out.
│   │   ├── src/
│   │   │   ├── main.py          web server entry point (/health)
│   │   │   ├── orchestrator.py  runs every camera, sends alerts
│   │   │   ├── pipeline.py      one camera: frame → people → faces → rules
│   │   │   ├── vision/          read camera, detect people/cars (YOLO), track them
│   │   │   ├── faces/           face recognition (resident / staff / unknown)
│   │   │   ├── behaviours/      the five alert rules
│   │   │   ├── llm/             Claude double-check
│   │   │   ├── storage/         save snapshots + clips (local disk or Cloudflare R2)
│   │   │   ├── api/             talk to the Smartes backend (+ a mock for demos)
│   │   │   └── auth/            HMAC signing of alerts
│   │   ├── tests/           unit tests + synthetic fixtures (no camera needed)
│   │   └── tools/           dev scripts: demo runner, smoke test, fixture tools
│   └── estate-api-stub/     ← DEV ONLY. NestJS stand-in for the Smartes backend.
└── docs/                    how it works, demo guide, face privacy, roadmap
```

## Start here

| I want to… | Read |
|---|---|
| Run a demo with my Hikvision camera | [docs/demo-hikvision.md](docs/demo-hikvision.md) |
| Understand how the pieces fit | [docs/architecture.md](docs/architecture.md) |
| Understand face recognition and the privacy rules | [docs/face-recognition.md](docs/face-recognition.md) |
| See what's done and what's next | [docs/roadmap.md](docs/roadmap.md) |
| Work on the Python service | [apps/ai/README.md](apps/ai/README.md) |
| Port the backend pieces into Smartes | [apps/estate-api-stub/README.md](apps/estate-api-stub/README.md) |

## Quick start (Windows, PowerShell)

```powershell
cd apps\ai
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
pytest tests/unit          # should all pass, no camera needed
```

Then follow [docs/demo-hikvision.md](docs/demo-hikvision.md).

## History

Built by Nazim (Oct 2026) through the vision, behaviour, storage and Claude
phases. Restructured and extended with face recognition when the project was
handed over. Nazim's original walkthrough document (describing the old layout)
is in git history: `git show 9e202b1 --stat`.
