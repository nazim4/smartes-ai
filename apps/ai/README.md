# smartes-ai: AI service

Python service that watches estate cameras, recognises residents and staff,
detects suspicious behaviour, and posts alerts to the Smartes estate app.
For the overall picture, see [docs/architecture.md](../../docs/architecture.md).

> **Python 3.11 or 3.12 only.** Python 3.13+ has no wheels for torch / opencv /
> ultralytics yet. On Windows create the venv with `py -3.11 -m venv venv`.

## Setup (Windows, PowerShell, from `apps\ai`)

```powershell
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1      # if blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -r requirements.txt
copy .env.example .env           # then edit .env
```

## Run

| What | Command |
|---|---|
| Unit tests (no camera) | `pytest tests/unit` |
| Mock Smartes backend + guard dashboard | `uvicorn src.api.mock_server:app --port 3000` |
| The AI service | `uvicorn src.main:app --port 8000` |
| Detection only, on a video or webcam | `python tools/pipeline_demo.py --source 0` |
| Check a camera / draw boxes to a file | `python tools/vision_smoke_test.py --source <rtsp-or-file> --save out.mp4` |

Full camera demo: [docs/demo-hikvision.md](../../docs/demo-hikvision.md).

## Code map

| Folder / file | What it does |
|---|---|
| `src/main.py` | FastAPI app: `/health`, `/`, `/files`. Starts the orchestrator. |
| `src/config.py` | All settings, read from `.env`. |
| `src/orchestrator.py` | Polls config, runs one thread per camera, enriches + posts alerts. |
| `src/pipeline.py` | One camera: frame → detect → track → faces → rules. |
| `src/vision/` | Frame reader (RTSP/file), YOLO detector, ByteTrack + pose. |
| `src/faces/` | Face detection + matching against enrolled people. |
| `src/behaviours/` | The five alert rules + geometry helpers. |
| `src/llm/` | Claude double-check of each alert. |
| `src/storage/` | Snapshot/clip upload: local disk or Cloudflare R2. |
| `src/api/` | Client for the Smartes backend, and the mock backend for demos. |
| `src/auth/` | HMAC-SHA256 signing. |
| `tests/unit/` | Fast tests. Must stay under ~10 s, no network or camera. |
| `tests/fixtures/synthetic/` | Hand-made track histories: one positive + one negative per rule. |
| `tests/fixtures/recorded/` | Real footage (git-ignored `.mp4`). |
| `tools/` | Dev scripts, see [tools/README.md](tools/README.md). |

Downloaded at runtime (git-ignored): YOLO weights (`*.pt`, in this folder),
face models (`models/*.onnx`), alert files and demo photos (`data/`).

## Adding a new rule

1. Create `src/behaviours/<name>.py` with a `Rule` subclass, a module-level `rule`,
   and a `check(history, camera, estate)` function (copy `restricted_night.py`).
2. Add a `BEHAVIOUR_*` constant in `src/behaviours/base.py`.
3. Add the module to `RULES` in `src/pipeline.py`.
4. Add `tests/fixtures/synthetic/<name>/positive_01.json` + `negative_01.json`
   (`tools/make_synthetic_fixture.py` helps) and a test.
