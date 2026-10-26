# Roadmap and handover

Where the project stands, and what to do next. "Phase" numbers come from
Nazim's original build plan.

## Done

| Area | Status |
|---|---|
| Phase 1 — service skeleton, config polling, estate API client | ✅ |
| Phase 2 — camera reading, YOLO detection, ByteTrack, pose | ✅ |
| Phase 3 — four behaviour rules, zones, snapshots/clips, HMAC-signed alerts | ✅ |
| Phase 4 — Claude double-check | ✅ |
| Face recognition (resident / staff / unknown) + `UNKNOWN_PERSON_NIGHT` | ✅ new |
| Mock estate app with guard dashboard, Hikvision demo setup | ✅ new |
| NestJS stub: `Person` model, people in config, key guard on config | ✅ new |

## Next — to win the pilot (demo)

- [ ] Run the [Hikvision demo](demo-hikvision.md) end to end; record a video of it.
- [ ] Tune the face match threshold and the loitering times on real footage
      from the demo camera. Save clips into `apps/ai/tests/fixtures/recorded/`.
- [ ] Draw real zones (fence, parking, restricted) for the demo camera.

## Next — to run a real pilot

- [ ] **Smartes app:** admin screen to enrol residents/staff with photo + consent.
- [ ] **Smartes app:** `GET /api/ai/config` and `POST /api/ai/alerts` (port from
      [apps/estate-api-stub](../apps/estate-api-stub/)).
- [ ] **Smartes app:** push notification to guards on duty; guard dashboard with
      *Real threat / False alarm* buttons (DB columns already exist).
- [ ] **Smartes app:** zone drawing tool on a camera snapshot (Nazim planned Konva for this).
- [ ] **Cloud:** GPU server + a way for estate cameras to reach it (VPN recommended,
      see [architecture.md](architecture.md#running-in-the-cloud-what-to-know)).
- [ ] **Storage:** switch `STORAGE_DRIVER=r2`, set a retention rule on the bucket.
- [ ] **Legal:** NDPA checklist in [face-recognition.md](face-recognition.md#privacy-and-the-law-nigeria-data-protection-act-2023).
- [ ] **Licence:** decide on Ultralytics (AGPL) — buy a licence or swap detector.

## Later

- [ ] Number-plate recognition at the gate, matched to residents' cars.
- [ ] Use guard feedback (false alarm reasons) to tune rules per estate.
- [ ] Cooldown per person instead of per camera, so two incidents close together
      both alert.
- [ ] Clips: currently ~10 s (50 frames at 5 fps) and `mp4v`, which some browsers
      won't play — re-encode to H.264.
- [ ] Visitor recognition via access codes.

## Known gaps in the code

- `main.py` allows CORS from any origin — tighten when the frontend origin is known.
- `HmacGuard` in the stub falls back to `'dev-secret'` if `HMAC_SECRET` is unset —
  don't copy that fallback into production.
