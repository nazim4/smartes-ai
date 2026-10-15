#!/usr/bin/env python3
"""
Generates a Word document walkthrough of the smartes-ai codebase
for the CTO review call.

Run:
    pip install python-docx
    python tools/generate_walkthrough_doc.py

Writes:
    docs/smartes-ai-walkthrough.docx
"""

from pathlib import Path

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT


AI_ROOT = Path(__file__).resolve().parent.parent          # apps/ai/
REPO_ROOT = AI_ROOT.parent.parent                          # repo root
OUT_PATH = REPO_ROOT / "docs" / "smartes-ai-walkthrough.docx"


def add_title(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(26)
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    return p


def add_subtitle(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(14)
    run.font.color.rgb = RGBColor(0x2E, 0x75, 0xB6)
    return p


def add_say(doc, text):
    """A SAY paragraph - what the presenter reads aloud."""
    p = doc.add_paragraph()
    run = p.add_run("SAY: ")
    run.bold = True
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x78)
    p.add_run(text).italic = True
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(8)
    return p


def add_open(doc, path):
    """An OPEN directive - a file or folder to open during the call."""
    p = doc.add_paragraph()
    run = p.add_run("OPEN: ")
    run.bold = True
    run.font.color.rgb = RGBColor(0xC5, 0x59, 0x11)
    mono = p.add_run(path)
    mono.font.name = "Consolas"
    mono.font.size = Pt(11)
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(6)
    return p


def add_run_block(doc, text):
    """A block of commands to run during the call."""
    p = doc.add_paragraph()
    run = p.add_run("RUN: ")
    run.bold = True
    run.font.color.rgb = RGBColor(0x2E, 0x75, 0xB6)
    p.paragraph_format.left_indent = Inches(0.25)

    code = doc.add_paragraph()
    code_run = code.add_run(text)
    code_run.font.name = "Consolas"
    code_run.font.size = Pt(11)
    code.paragraph_format.left_indent = Inches(0.5)
    code.paragraph_format.space_after = Pt(8)
    return p


def add_code(doc, text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(10)
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.space_after = Pt(8)
    return p


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for para in hdr[i].paragraphs:
            for run in para.runs:
                run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    doc.add_paragraph()
    return table


def build():
    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    # --- TITLE PAGE ----------------------------------------------------
    add_title(doc, "smartes-ai")
    add_subtitle(doc, "Codebase Walkthrough for CTO Review")
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Prepared for: CTO Review Call\n").italic = True
    p.add_run("Repo: github.com/nazim4/smartes-ai\n").italic = True
    p.add_run("Version: as of the folder-refactor merge").italic = True

    doc.add_page_break()

    # --- HOW TO USE ----------------------------------------------------
    doc.add_heading("How to use this document", level=1)
    doc.add_paragraph(
        "This is a presentation script. Read the SAY lines out loud during "
        "the call. Open the OPEN paths on screen as you go. Run the RUN "
        "commands live where indicated. The whole walkthrough takes about "
        "25 minutes at a natural pace."
    )
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.add_run("Colour key:\n").bold = True
    p.add_run("SAY  ").bold = True
    p.add_run("= read aloud.  ")
    p.add_run("OPEN  ").bold = True
    p.add_run("= screen-share this file or folder.  ")
    p.add_run("RUN  ").bold = True
    p.add_run("= execute in the terminal on the call.")

    doc.add_page_break()

    # --- OPENING -------------------------------------------------------
    doc.add_heading("Opening (2 minutes)", level=1)
    add_open(doc, "github.com/nazim4/smartes-ai")
    add_say(
        doc,
        "This is smartes-ai - a standalone repo. It becomes the AI security "
        "camera add-on we've been planning. Right now the repo has one "
        "working thing and a lot of correctly-named empty space. The working "
        "thing is the detection logic - the four behaviours from the build "
        "plan. The empty space is where the vision pipeline, the HTTP layer, "
        "and the LLM check will go."
    )
    add_say(
        doc,
        "The repo is deliberately separate from the main Smartes codebase so "
        "we can build without touching production. When we're ready, "
        "apps/ai/ and packages/contracts/ merge in verbatim. The two stub "
        "apps get deleted. There's a documented merge plan I'll show you."
    )

    # --- SECTION 1 -----------------------------------------------------
    doc.add_heading("Section 1 - Top-Level Layout (2 minutes)", level=1)
    add_open(doc, "Repo file tree")
    add_say(doc, "Five top-level folders. Only two matter right now.")
    add_table(
        doc,
        ["Folder", "Purpose", "Status"],
        [
            ["apps/ai/", "The Python AI service", "Active"],
            ["apps/stubs/", "Dev-only NestJS and Next.js stubs - deleted at merge", "Empty"],
            ["packages/contracts/", "Shared Zod schemas + JSON Schema exports", "Empty"],
            ["infra/", "Provisioning scripts (RunPod, relay box)", "Empty"],
            ["docs/", "Contracts, runbooks, ADRs, legal", "Empty"],
        ],
    )
    add_say(
        doc,
        "Every folder has a README that states its purpose, its build-plan "
        "phase, and what it talks to. That's how a developer figures out "
        "where they are in three seconds."
    )
    add_open(doc, "apps/stubs/README.md")
    add_say(
        doc,
        "See this one - it says 'DELETED AT MERGE' in the first line. That's "
        "deliberate. Nothing in stubs/ is production code. At merge time, "
        "rm -rf apps/stubs/ is the whole cleanup."
    )

    # --- SECTION 2 -----------------------------------------------------
    doc.add_heading("Section 2 - The AI Service (3 minutes)", level=1)
    add_open(doc, "apps/ai/")
    add_say(
        doc,
        "This is the actual product. Python 3.11, FastAPI, and the AI stack "
        "- OpenCV, Ultralytics, supervision. Everything pinned in "
        "requirements.txt. CI installs the same versions, so dev and "
        "production match."
    )
    add_open(doc, "apps/ai/src/")
    add_say(
        doc,
        "Six folders under src/, each mapped to a phase of the build plan."
    )
    add_table(
        doc,
        ["Folder", "Phase", "Content today"],
        [
            ["behaviours/", "3", "The four detection rules - complete"],
            ["auth/", "3", "HMAC signing - complete"],
            ["vision/", "2", "Empty - next to build"],
            ["api/", "1, 3, 5", "Empty"],
            ["llm/", "4", "Empty"],
            ["storage/", "3", "Empty"],
        ],
    )
    add_say(
        doc,
        "So out of six subfolders, two have real content. The other four are "
        "placeholders with READMEs that say what will go there and when. "
        "That's the phase-by-phase build in code form."
    )

    # --- SECTION 3 -----------------------------------------------------
    doc.add_heading("Section 3 - The Service Entrypoint (2 minutes)", level=1)
    add_open(doc, "apps/ai/src/main.py")
    add_say(
        doc,
        "FastAPI app. Two routes right now: GET /health returns a JSON "
        "status, GET / returns metadata. The /health route is what the "
        "estate app will eventually poll to know if the AI service is up."
    )
    add_open(doc, "apps/ai/src/config.py")
    add_say(
        doc,
        "All settings come through here - pydantic-settings. Every value the "
        "service needs is either an environment variable or a .env value. "
        "There's validation on frame_rate (1-30) and config_poll_seconds "
        "(10-600), so a typo fails at startup instead of quietly "
        "misbehaving later."
    )
    add_say(
        doc,
        "This is where the estate app URL lives, the shared AI key, the "
        "HMAC secret, Cloudflare R2 credentials - everything. No hardcoded "
        "paths anywhere in the codebase."
    )

    # --- SECTION 4 -----------------------------------------------------
    doc.add_heading("Section 4 - The Rules Package (10 minutes)", level=1)
    add_open(doc, "apps/ai/src/behaviours/")
    add_say(
        doc,
        "This is the product logic. Four Python files, one per behaviour "
        "from page 10 of the build plan. Nothing else in the repo decides "
        "whether something is suspicious - this does."
    )
    add_open(doc, "apps/ai/src/behaviours/base.py")
    add_say(
        doc,
        "Three dataclasses define the contract between the vision layer and "
        "the rules layer."
    )
    doc.add_paragraph("TrackPoint - one observation of one tracked entity: timestamp, foot position, bounding box, optional pose keypoints, class (person / car / motorcycle)", style="List Bullet")
    doc.add_paragraph("CameraCtx - camera ID, zones, resolution", style="List Bullet")
    doc.add_paragraph("EstateCtx - estate ID, night hours window", style="List Bullet")
    add_say(
        doc,
        "The abstract Rule class has one method: check(history, camera, "
        "estate). Returns either None or a hit dict. That's the entire "
        "interface. Every behaviour implements it the same way."
    )
    add_say(
        doc,
        "Constants at the top come straight from the spec: FPS = 5.0, "
        "COOLDOWN_SECONDS = 120 - that's the two-minute anti-spam window "
        "from the plan. is_night() handles windows that cross midnight, "
        "which is a subtle bug in most naive implementations."
    )
    add_open(doc, "apps/ai/src/behaviours/geometry.py")
    add_say(
        doc,
        "Four geometry helpers - pure functions, no state. Point-in-polygon, "
        "line crossing, distance, bounding-box centre. These are the only "
        "math the rules need."
    )

    doc.add_heading("The four rule files", level=2)

    doc.add_heading("fence_climb.py", level=3)
    add_say(
        doc,
        "Behaviour 1, HIGH severity. Two independent triggers either fire "
        "the alert: hips above the fence line for 0.5 seconds (from YOLO "
        "pose keypoints), or a person's foot path crosses the fence "
        "polyline. Both are needed because either signal alone can miss "
        "cases - pose can glitch, and crossing detection misses someone "
        "who vaults from a stationary position."
    )

    doc.add_heading("restricted_night.py", level=3)
    add_say(
        doc,
        "Behaviour 2, HIGH severity. Person stays inside a RESTRICTED "
        "polygon for 2 seconds or more during the estate's night hours. "
        "The night-hours check happens on every frame, so a person's dwell "
        "timer resets the moment the clock crosses out of night."
    )

    doc.add_heading("loitering.py", level=3)
    add_say(
        doc,
        "Behaviour 4, MEDIUM severity. 90 seconds by day, 45 seconds at "
        "night - but if the day/night boundary is crossed mid-dwell, the "
        "timer restarts. Otherwise someone who arrives at 21:59 could "
        "trigger a 90-second daytime threshold at 22:00 exactly when "
        "they've become a night-time concern."
    )

    doc.add_heading("car_door.py", level=3)
    add_say(
        doc,
        "Behaviour 3, MEDIUM severity, the most complex. A person stops "
        "next to 2 or more distinct cars within a 2-minute window, spending "
        "at least 3 seconds at each. Cars come from the same track history "
        "- class 1 or 2. If the person has pose keypoints, we require a "
        "wrist near the car's bounding box (the 'hand near the door' signal "
        "from the spec). If not, fall back to proximity alone."
    )
    add_say(
        doc,
        "Every threshold is a named constant at the top of its file. So you "
        "can tune HALF_ABOVE_SEC, or DWELL_DAY_SEC, or MIN_DISTINCT_CARS "
        "without touching logic. When we get real footage and start tuning "
        "per-estate, this is where the adjustments live."
    )

    # --- SECTION 5 -----------------------------------------------------
    doc.add_heading("Section 5 - HMAC Signing (2 minutes)", level=1)
    add_open(doc, "apps/ai/src/auth/hmac.py")
    add_say(
        doc,
        "Every alert we send to the estate app is signed with HMAC-SHA256 "
        "using a shared secret. The signature goes in an x-ai-signature "
        "header. On the estate app side, the same signature is computed "
        "from the raw request body and compared in constant time."
    )
    add_say(
        doc,
        "This means even if someone gets the x-ai-key, they can't forge "
        "alerts without the HMAC secret. And the signature covers the "
        "payload, so tampering invalidates it. Spec page 8."
    )

    # --- SECTION 6 -----------------------------------------------------
    doc.add_heading("Section 6 - Tests (3 minutes)", level=1)
    add_open(doc, "apps/ai/tests/unit/")
    add_say(
        doc,
        "16 tests. Two for the health endpoint, four for HMAC, ten for the "
        "rules. They run on every push. CI takes about 90 seconds."
    )
    add_open(doc, "apps/ai/tests/unit/conftest.py")
    add_say(
        doc,
        "The conftest loads JSON fixtures - files holding a track history, "
        "camera zones, and estate config - and turns them into the same "
        "TrackPoint objects the live pipeline will produce. So the tests "
        "exercise the exact same code path as real video."
    )
    add_open(doc, "apps/ai/tests/fixtures/synthetic/fence_climb/positive_01.json")
    add_say(
        doc,
        "Each fixture is labelled positive (must fire) or negative (must "
        "stay silent). This one is a synthetic fence climb - six track "
        "points spanning one second, with keypoints putting hips above the "
        "fence line. The rule must fire."
    )
    add_say(
        doc,
        "If any rule change makes a positive stop firing or a negative "
        "start firing, the tests catch it before it lands."
    )
    add_open(doc, "apps/ai/tools/make_synthetic_fixture.py")
    add_say(
        doc,
        "We generate fixtures from parameters instead of hand-writing JSON. "
        "When real footage arrives, we swap this generator for one that "
        "reads video - the rules don't change."
    )

    # --- SECTION 7 -----------------------------------------------------
    doc.add_heading("Section 7 - The Visualiser (2 minutes)", level=1)
    add_open(doc, "apps/ai/tools/visualize_fixture.py")
    add_say(
        doc,
        "This is the tool I want to show you. It loads a fixture, replays "
        "it frame by frame through the rule, and draws a matplotlib plot of "
        "the camera's top-down view. Zone as a coloured polygon, track as "
        "dots, red circle the moment the rule fires."
    )
    add_run_block(doc, "python tools/visualize_fixture.py fence_climb")
    add_say(
        doc,
        "Yellow band is the fence line. Track crosses it, red circle marks "
        "where the rule fired. And here's the negative case - same rule, "
        "same camera, track never crosses. No red circle. That's how we "
        "proved the rules worked before touching any hardware."
    )

    # --- SECTION 8 -----------------------------------------------------
    doc.add_heading("Section 8 - CI and Merge Plan (2 minutes)", level=1)
    add_open(doc, ".github/workflows/")
    add_say(
        doc,
        "Four workflow files. Only ai.yml runs on PRs right now - it tests "
        "the Python service. The other three are parked with "
        "workflow_dispatch only, because the stubs and contracts are empty. "
        "When Phase 3 starts filling them in, we flip the triggers back on "
        "in the same commit that gives them a package.json."
    )
    add_open(doc, "docs/MERGE-TO-SMARTES.md")
    add_say(
        doc,
        "This is the merge plan. When we're ready: copy apps/ai/ and "
        "packages/contracts/ into Smartes; port the NestJS modules from "
        "apps/stubs/reference-api/ into the real backend; delete "
        "apps/stubs/. The AI service doesn't change - it talks to Smartes "
        "over HTTPS, not over shared code."
    )

    # --- SECTION 9 -----------------------------------------------------
    doc.add_heading("Section 9 - Honest Gaps (2 minutes)", level=1)
    add_say(doc, "What's not built, in the order it'll get built.")
    add_table(
        doc,
        ["Not built", "Why it's next", "Effort"],
        [
            ["Vision pipeline", "Rules need TrackPoints from real video", "1 commit"],
            ["HTTP client", "AI service to estate app endpoints", "1 commit"],
            ["Storage layer (R2)", "Snapshot and clip uploads", "1 commit"],
            ["Claude double-check", "Phase 4 alert verification", "1 commit"],
            ["Contracts package", "Shared Zod schemas", "1 commit"],
            ["Reference API", "NestJS stub for local testing", "1 commit"],
            ["Zone editor + alert screen", "Next.js stubs", "2 commits"],
            ["Provisioning scripts", "RunPod + relay box", "1 commit"],
        ],
    )
    add_say(
        doc,
        "The key point: none of what's left is algorithmically novel. Vision "
        "is YOLO + ByteTrack, both mature. The endpoints are standard "
        "NestJS. The contracts package is Zod schemas. The rules - the part "
        "that could have been hard - are done, tested, and visually "
        "verified."
    )

    # --- SECTION 10 ----------------------------------------------------
    doc.add_heading("Section 10 - Open Decisions (1 minute)", level=1)
    add_say(doc, "Two decisions I want your input on.")
    doc.add_paragraph(
        "Ultralytics licence. AGPL-3.0 works for building, but the moment "
        "we charge estates we either buy the enterprise licence (~$2-5k/year) "
        "or switch to RT-DETR (Apache 2.0). The code is already set up for "
        "the swap - the detector is behind an interface. We should decide "
        "before Phase 5, and there's an ADR stub in docs/decisions/ to "
        "record it.",
        style="List Number",
    )
    doc.add_paragraph(
        "Merge timing. My recommendation is we merge into Smartes after the "
        "vision pipeline lands (Phase 2 complete) so we can demo end-to-end "
        "before touching production. But if you want to merge earlier, we "
        "can.",
        style="List Number",
    )

    # --- APPENDIX ------------------------------------------------------
    doc.add_page_break()
    doc.add_heading("Appendix A - File Map for Screen Sharing", level=1)
    add_code(
        doc,
        "smartes-ai/\n"
        "├── apps/\n"
        "│   ├── ai/\n"
        "│   │   ├── src/\n"
        "│   │   │   ├── main.py              <- FastAPI, /health route\n"
        "│   │   │   ├── config.py            <- pydantic-settings\n"
        "│   │   │   ├── auth/hmac.py         <- HMAC-SHA256\n"
        "│   │   │   └── behaviours/\n"
        "│   │   │       ├── base.py          <- TrackPoint, CameraCtx, Rule\n"
        "│   │   │       ├── geometry.py      <- polygon, line, distance\n"
        "│   │   │       ├── fence_climb.py   <- Behaviour 1, HIGH\n"
        "│   │   │       ├── restricted_night.py  <- Behaviour 2, HIGH\n"
        "│   │   │       ├── car_door.py      <- Behaviour 3, MEDIUM\n"
        "│   │   │       └── loitering.py     <- Behaviour 4, MEDIUM\n"
        "│   │   ├── tests/\n"
        "│   │   │   ├── unit/                <- 16 tests\n"
        "│   │   │   └── fixtures/synthetic/  <- 8 JSON fixtures\n"
        "│   │   ├── tools/\n"
        "│   │   │   ├── make_synthetic_fixture.py\n"
        "│   │   │   └── visualize_fixture.py <- the demo\n"
        "│   │   ├── requirements.txt\n"
        "│   │   ├── pyproject.toml\n"
        "│   │   └── Dockerfile.dev\n"
        "│   └── stubs/                       <- DELETED AT MERGE\n"
        "├── packages/contracts/              <- Phase 3\n"
        "├── infra/                           <- Phase 1, 6\n"
        "└── docs/\n"
        "    ├── decisions/                   <- ADRs\n"
        "    ├── runbooks/                    <- operator guides\n"
        "    └── legal/                       <- DPA, signage"
    )

    doc.add_heading("Appendix B - Suggested Call Structure (25 min)", level=1)
    add_table(
        doc,
        ["Minutes", "Section", "What to show"],
        [
            ["0-2", "Opening", "Repo purpose"],
            ["2-4", "Top-level layout", "Folder READMEs, stubs note"],
            ["4-7", "AI service structure", "src/ tree, config, main"],
            ["7-17", "Rules package", "base.py, then each behaviour"],
            ["17-19", "HMAC", "hmac.py"],
            ["19-22", "Tests + visualiser", "pytest + matplotlib live"],
            ["22-24", "CI + merge plan", "Workflow files, MERGE doc"],
            ["24-25", "Open decisions + next steps", "Licence, merge timing"],
        ],
    )
    add_say(
        doc,
        "If you only have 15 minutes: skip config, HMAC, and the merge plan. "
        "Focus on the rules package and the visualiser - those are what your "
        "CTO needs to see."
    )

    doc.add_heading("Appendix C - Opening Line to Start the Call", level=1)
    add_say(
        doc,
        "The short version: the detection logic is done and tested. The "
        "service shell runs. CI is green. The next commit wires in the "
        "vision pipeline so we can consume a real camera feed. Everything "
        "else is on the roadmap in a folder that already has the right "
        "name. Let me walk you through the tree."
    )

    # --- SAVE ----------------------------------------------------------
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_PATH))
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    build()