Purpose: Label each tracked person as RESIDENT, STAFF, UNKNOWN or UNVERIFIED.
Files:
- engine.py   - OpenCV YuNet (find face) + SFace (face -> 128 numbers). Models auto-download to apps/ai/models/.
- gallery.py  - the estate's enrolled people (from GET /api/ai/config), matched by cosine similarity.
- identity.py - per-camera voting so one blurry frame never labels anyone.
Talks to: upstream - src/pipeline.py (person boxes + frames); downstream - TrackPoint.identity, alert "person" field.
Privacy: embeddings live in memory only. Faces of unknown people are never stored. See docs/face-recognition.md.
