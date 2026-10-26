# Face recognition

## What it does

For every person the camera tracks, the AI decides one of:

| Label | Meaning |
|---|---|
| `RESIDENT` | Face matched an enrolled resident (2+ matching reads) |
| `STAFF` | Face matched enrolled staff — guards, cleaners, domestic staff |
| `UNKNOWN` | Face seen clearly 3+ times, matches no one enrolled |
| `UNVERIFIED` | No clear face yet (back turned, too far, too dark, or no one enrolled) |

`UNKNOWN` at night raises `UNKNOWN_PERSON_NIGHT`. Every other alert carries the
label too, so a guard sees *"FENCE_CLIMB — UNKNOWN"* or *"LOITERING — RESIDENT: Ada Obi"*.

Code: [apps/ai/src/faces/](../apps/ai/src/faces/)

## How it works

1. **Enrolment** — the estate admin uploads one or more clear, front-facing photos
   of each resident/staff member in the Smartes app. The backend lists them in
   `GET /api/ai/config` under `people`.
2. **Gallery** — the AI downloads each photo once, finds the face (YuNet), and turns
   it into 128 numbers (SFace). These "embeddings" stay **in memory only**.
3. **Reading faces** — about once a second for each tracked person, the AI looks
   in the top part of their body box for a face, embeds it and compares it with
   every enrolled face (cosine similarity, threshold `0.363`).
4. **Voting** — one read never decides. 2 matching reads → named. 3 non-matching
   clear reads → `UNKNOWN`. Once someone is named we stop reading their face.

## Making it work well on real cameras

- **Faces need pixels.** Below ~40 px wide, a face is ignored. A 1080p camera sees a
  usable face up to roughly 5–8 m away. Put face recognition on **gate and
  entrance cameras** at head height, not on perimeter cameras. Turn it off per
  camera with `faceRecognition: false`.
- **Use the main stream** (Hikvision `.../Channels/101`), not the sub-stream.
- **Night IR images are grey and flat.** Matching works worse at night; expect more
  `UNVERIFIED`. Good gate lighting helps more than anything else.
- **Enrolment photos:** front-facing, good light, no sunglasses, face filling a
  good part of the photo. 2–3 photos per person (different days/lighting) is better than 1.
- **Tune the threshold** on your own footage before going live: too low → strangers
  matched as residents; too high → residents marked `UNKNOWN`.

## Privacy and the law (Nigeria Data Protection Act 2023)

Face embeddings are **biometric data**, which the NDPA treats as *sensitive
personal data*. Before a real pilot, Smartes needs:

- [ ] **Consent** from each enrolled person (the `consentAt` column in the stub's
      `Person` model is there for this). Staff consent should be in writing.
- [ ] **Visible notices** at estate entrances that AI cameras with face recognition are in use.
- [ ] A **Data Protection Impact Assessment** (DPIA) — required for large-scale
      processing of sensitive data. Registration with the NDPC may apply depending on volume.
- [ ] **Deletion** when a resident moves out or staff leave (delete the `Person`
      row; the AI drops them on the next config poll).
- [ ] **Retention** limits for snapshots and clips (set a lifecycle rule on the R2 bucket).
- [ ] **Data processing agreement** with each estate (the estate is the data
      controller; Smartes processes on its behalf).

Built-in protections:

- Embeddings of enrolled people live in RAM only; restart the service and they're
  rebuilt from the photos.
- **Faces of unknown people are never stored or remembered** across visits.
  `UNKNOWN` only lasts while that person is in view.
- The Claude double-check is told to judge actions only — never looks, clothing,
  age, gender or skin colour.

Get a Nigerian data-protection lawyer to review this before the first real estate
goes live. This page is engineering guidance, not legal advice.

## Not built yet

- Admin upload screen in the real Smartes app (the stub only has the data model).
- Recognising **visitors** (e.g. photo taken at the gate with their access code).
- Remembering a stranger across cameras/visits (deliberately not built; it's
  tracking people who never consented).
