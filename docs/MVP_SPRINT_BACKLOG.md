# Verve MVP — Sprint Backlog

**Planning horizon:** 8 sprints × 2 weeks (16 weeks) — adjustable  
**Team assumption:** 1 full-stack, 1 mobile, 1 ML/backend (part-time), 1 designer (part-time)  
**Definition of Done:** Merged to `main`, deployed to staging, acceptance criteria met, Sentry receiving events

---

## Sprint map (overview)

| Sprint | Theme | Demo milestone |
|--------|-------|----------------|
| S1 | Foundation + API skeleton | Login + DB + health |
| S2 | Domain API + auth | Learners + sessions CRUD |
| S3 | Mobile shell + mock UI | All screens navigable |
| S4 | Upload pipeline | Files land in S3/MinIO |
| S5 | Worker mock AI | End-to-end to mock report |
| S6 | Real telemetry + summary | Harsh brake/accel live |
| S7 | Vision v1 + admin | MediaPipe + dashboard |
| S8 | Pilot hardening | QA, security, deploy |

---

## Sprint 1 — Foundation (Weeks 1–2)

**Objective:** Runnable monorepo, API, database, CI skeleton.

### Backlog

| ID | Story | Points | Owner |
|----|-------|--------|-------|
| S1-1 | Init repo structure (`apps/api`, `apps/mobile`, `apps/admin`, `workers/ai-pipeline`) | 2 | FS |
| S1-2 | Docker Compose: Postgres, MinIO, ElasticMQ | 3 | FS |
| S1-3 | FastAPI app scaffold + `/health` | 2 | FS |
| S1-4 | Alembic migrations: schools, users, learners, vehicles, sessions | 5 | FS |
| S1-5 | JWT auth: login, `/me`, password hashing | 5 | FS |
| S1-6 | Seed pilot school + instructor + admin users | 2 | FS |
| S1-7 | GitHub Actions: lint + test API on PR | 3 | FS |
| S1-8 | Sentry SDK wired to API (staging DSN) | 2 | FS |

### Files to create

```
apps/api/app/main.py
apps/api/app/core/config.py
apps/api/app/core/security.py
apps/api/app/models/*
apps/api/alembic/versions/001_initial.py
infra/docker/docker-compose.yml
apps/api/scripts/seed_pilot.py
```

### Commands

```bash
cd infra/docker && docker compose up -d
cd apps/api && pip install -e ".[dev]" && alembic upgrade head
python scripts/seed_pilot.py
uvicorn app.main:app --reload
curl http://localhost:8000/v1/health
```

### Tests

- [ ] `pytest tests/test_health.py`
- [ ] `pytest tests/test_auth.py` — login success/fail
- [ ] Migration up/down on clean DB

### Acceptance criteria

- [ ] Demo instructor can log in via curl/Postman
- [ ] `/me` returns role and school_id

### Risks

- Docker on Windows/Android dev machines — document WSL2

**Next prompt:** “Implement Sprint 2 learner and session endpoints per API_CONTRACT.md”

---

## Sprint 2 — Domain API (Weeks 3–4)

**Objective:** Complete instructor-facing API except real S3.

### Backlog

| ID | Story | Points |
|----|-------|--------|
| S2-1 | `GET/POST /learners` with RBAC | 5 |
| S2-2 | `POST /learners/{id}/consent` + consent_records | 3 |
| S2-3 | `GET /vehicles` | 2 |
| S2-4 | `POST /sessions`, `PATCH end`, state machine guards | 8 |
| S2-5 | `upload-init` with mocked presigned URLs (MinIO) | 5 |
| S2-6 | `upload-complete` + media_files rows | 5 |
| S2-7 | `GET /sessions`, `GET /sessions/{id}` | 3 |
| S2-8 | `PUT /sessions/{id}/notes` | 2 |
| S2-9 | OpenAPI export to `docs/openapi/v1.openapi.json` | 2 |

### Tests

- [ ] Consent required before session create
- [ ] Instructor cannot read other instructor’s session (403)
- [ ] Invalid state transition returns 409

### Acceptance criteria

- [ ] Postman collection runs full session lifecycle (mock upload)

### Risks

- RBAC bugs — write integration tests per role

---

## Sprint 3 — Mobile UI shell (Weeks 5–6)

**Objective:** All 12 screens with mock data and polished UX.

### Backlog

| ID | Story | Points |
|----|-------|--------|
| S3-1 | Expo project + navigation (Expo Router) | 3 |
| S3-2 | Theme tokens + shared UI components | 5 |
| S3-3 | Login + SecureStore auth | 5 |
| S3-4 | Learners list + add learner (mock API) | 5 |
| S3-5 | Consent + start + recording screens | 8 |
| S3-6 | Upload + processing + report + notes (fixtures) | 8 |
| S3-7 | History + settings | 3 |
| S3-8 | Telemetry recorder service (local file only) | 5 |

### Tests

- [ ] Detox or Maestro: login → start session → mock report (1 flow)
- [ ] Manual Android device smoke

### Acceptance criteria

- [ ] Design review sign-off on traffic-light report screen
- [ ] British English copy review

### Risks

- Expo Router learning curve — lock patterns in S3-1

---

## Sprint 4 — Integration + real upload (Weeks 7–8)

**Objective:** Mobile connected to API; files in MinIO/S3.

### Backlog

| ID | Story | Points |
|----|-------|--------|
| S4-1 | API client layer + token refresh handling | 5 |
| S4-2 | Wire learners, consent, sessions to API | 8 |
| S4-3 | Real presigned upload (MinIO) + progress UI | 8 |
| S4-4 | Upload retry logic | 5 |
| S4-5 | SQS enqueue on upload-complete | 5 |
| S4-6 | Sentry mobile integration | 2 |

### Tests

- [ ] E2E: create session, upload 3 files, verify DB rows
- [ ] CORS and presigned expiry tested

### Acceptance criteria

- [ ] 500MB test video uploads on Wi‑Fi without crash

### Risks

- Android background kill — document “keep app open while uploading”

---

## Sprint 5 — AI worker mock pipeline (Weeks 9–10)

**Objective:** Session reaches `complete` with mock events and summary.

### Backlog

| ID | Story | Points |
|----|-------|--------|
| S5-1 | Worker scaffold: SQS consumer, config, logging | 5 |
| S5-2 | Download media from S3 to temp | 3 |
| S5-3 | Mock detectors → insert ai_events | 5 |
| S5-4 | Mock summary + coaching point templates | 5 |
| S5-5 | `GET /sessions/{id}/summary` API | 5 |
| S5-6 | Mobile processing poll + report from API | 5 |

### Tests

- [ ] Worker unit: job → 5 events + summary in DB
- [ ] API returns 202 while processing, 200 when complete

### Acceptance criteria

- [ ] Full happy path without manual DB edits

### Risks

- Worker OOM on large video — stream/download selectively in S6+

---

## Sprint 6 — Telemetry analysis (Weeks 11–12)

**Objective:** Real harsh braking/acceleration; rule-based coaching points.

### Backlog

| ID | Story | Points |
|----|-------|--------|
| S6-1 | Parse telemetry_json in worker | 5 |
| S6-2 | TelemetryDetector with configurable thresholds | 5 |
| S6-3 | Bulk insert telemetry_points (optional) | 3 |
| S6-4 | ScoreCalculator from event counts | 5 |
| S6-5 | CoachingPointGenerator (template-based) | 5 |
| S6-6 | Mobile: attach telemetry automatically on upload | 3 |

### Tests

- [ ] Fixture telemetry file triggers expected events
- [ ] Summary scores within expected ranges

### Acceptance criteria

- [ ] Known synthetic telemetry produces 2+ real events

---

## Sprint 7 — Vision + admin dashboard (Weeks 13–14)

**Objective:** MediaPipe distraction + YOLO tailgating (basic); admin pilot views.

### Backlog

| ID | Story | Points |
|----|-------|--------|
| S7-1 | HeadPoseDetector (MediaPipe) sampled frames | 8 |
| S7-2 | VehicleGapDetector (YOLOv8n) sampled frames | 8 |
| S7-3 | Mark `no_head_check` experimental + lower confidence | 3 |
| S7-4 | Next.js admin: login + layout + overview | 8 |
| S7-5 | Admin sessions, failed uploads, processing queue | 8 |
| S7-6 | AI validation UI (verve_admin) | 5 |
| S7-7 | Export CSV endpoint + page | 3 |

### Tests

- [ ] CV unit tests on 30s sample clips (checked into `workers/ai-pipeline/tests/fixtures/`)
- [ ] Admin RBAC test: school_admin blocked from validate POST

### Acceptance criteria

- [ ] Cabin sample clip produces distraction event
- [ ] Admin sees failed upload from S4 test

### Risks

- Model size on worker — use `yolov8n.pt` only

---

## Sprint 8 — Pilot hardening (Weeks 15–16)

**Objective:** Production deploy, QA, privacy, pilot runbook.

### Backlog

| ID | Story | Points |
|----|-------|--------|
| S8-1 | Retention job + S3 lifecycle policy documented | 5 |
| S8-2 | Rate limiting on login | 2 |
| S8-3 | Security pass: RBAC audit, dependency scan | 5 |
| S8-4 | Privacy review checklist + consent copy sign-off | 3 |
| S8-5 | Staging + production deploy scripts (ECS or EC2 MVP) | 8 |
| S8-6 | Pilot runbook + instructor quick-start PDF | 3 |
| S8-7 | Load test: 10 concurrent uploads | 5 |
| S8-8 | Bug bash + P0/P1 fixes | 8 |

### Tests

- [ ] Full pilot acceptance criteria from PRODUCT_REQUIREMENTS.md §7
- [ ] Pen test lite checklist (OWASP top 5)

### Acceptance criteria

- [ ] Driving school demo dry-run completed
- [ ] Rollback procedure documented

### Risks

- Scope creep — freeze features after S7

---

## Post-sprint backlog (prioritised)

| ID | Story | Priority |
|----|-------|----------|
| P-1 | Refresh tokens | P2 |
| P-2 | `POST /admin/sessions/{id}/requeue` | P2 |
| P-3 | Presigned video playback in admin | P2 |
| P-4 | LLM coaching summary (OpenAI) | P3 |
| P-5 | Learner read-only app | P3 |
| P-6 | DSAR export API | P1 (legal timeline dependent) |
| P-7 | iOS build | P3 |
| P-8 | Terraform full infra | P2 |

---

## Cross-cutting tasks (every sprint)

- Update OpenAPI spec when API changes
- Migration review before merge
- Staging deploy on sprint end
- Demo recording for stakeholders

---

## Estimation summary

| Sprint | Story points (approx) |
|--------|----------------------|
| S1 | 24 |
| S2 | 35 |
| S3 | 37 |
| S4 | 33 |
| S5 | 28 |
| S6 | 26 |
| S7 | 43 |
| S8 | 39 |

**Total:** ~265 points — trim S7 CV scope if behind schedule (ship distraction-only, defer tailgating to P-9).

---

## Dependency graph

```mermaid
flowchart TD
    S1[Sprint 1 Foundation] --> S2[Sprint 2 Domain API]
    S2 --> S4[Sprint 4 Upload]
    S3[Sprint 3 Mobile UI] --> S4
    S4 --> S5[Sprint 5 Mock Worker]
    S5 --> S6[Sprint 6 Telemetry]
    S5 --> S7[Sprint 7 Vision + Admin]
    S6 --> S7
    S7 --> S8[Sprint 8 Hardening]
```

---

## Pilot launch checklist

- [ ] Production HTTPS certificates
- [ ] S3 bucket private, lifecycle 30d on `road_video`/`cabin_video`
- [ ] SQS DLQ monitored
- [ ] Sentry alerts to Slack
- [ ] Instructor accounts created
- [ ] Vehicles seeded
- [ ] Consent process agreed with school DPO
- [ ] Support channel (email) staffed
- [ ] Rollback tested

---

## Reference documents

| Doc | Use |
|-----|-----|
| `PRODUCT_REQUIREMENTS.md` | Acceptance criteria |
| `SYSTEM_ARCHITECTURE.md` | Service boundaries |
| `DATABASE_SCHEMA.md` | Migrations |
| `API_CONTRACT.md` | Endpoint implementation |
| `MOBILE_APP_SCREENS.md` | UI build |
| `ADMIN_DASHBOARD_SCREENS.md` | Admin build |
| `MASTER_BUILD_PROMPT.md` | Stages 2–13 alignment |
