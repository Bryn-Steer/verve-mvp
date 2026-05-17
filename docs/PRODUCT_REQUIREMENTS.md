# Verve MVP — Product Requirements

**Version:** 1.0  
**Status:** Pilot-ready MVP  
**Last updated:** 2026-05-17

---

## 1. Product summary

Verve is an AI-assisted post-lesson coaching platform for driving schools. Instructors record dual-camera dashcam footage and phone telemetry during a lesson; after upload, a cloud pipeline analyses behaviour and produces a constructive feedback report for the instructor and learner.

**Pilot hypothesis:** Post-session AI feedback increases learner self-awareness, improves instructor coaching focus, and correlates with measurable behaviour change over multiple lessons.

**MVP bar:** A controlled driving-school pilot can run end-to-end (login → session → upload → processing → report) without manual engineering intervention for happy-path sessions.

---

## 2. Users and jobs-to-be-done

| Persona | Primary job | Success in pilot |
|--------|-------------|------------------|
| **Driving instructor** | Run a lesson, capture session, review feedback, add notes | Completes session flow in &lt;2 min post-lesson; trusts top-3 coaching points |
| **Learner driver** | Understand what to improve (via instructor) | Sees clear, non-judgemental summary when instructor shares |
| **Driving school admin** | Monitor pilot health, consent, failures | Sees upload/processing health and engagement weekly |
| **Verve internal admin** | Validate AI events, tune thresholds, export metrics | Can flag false positives and export CSV for pilot review |

---

## 3. MVP scope

### In scope

- Android-first React Native (Expo) instructor app
- JWT authentication (instructor, school admin, verve admin roles)
- Learner CRUD scoped to instructor / school
- Explicit learner consent before recording
- Session lifecycle: create → record → end → upload → process → complete/failed
- Presigned S3 uploads (road video, cabin video, telemetry JSON)
- Background/resumable upload with progress UI
- Processing status polling
- Feedback report: scores, detected events, top 3 coaching points
- Instructor notes on session
- Learner session history (instructor view)
- Admin dashboard: sessions, failures, queue, engagement, AI validation, export
- AI worker: telemetry thresholds + cabin CV (MediaPipe) + road CV (YOLO) — staged; mock acceptable for Stage 7
- GDPR-aligned consent records and configurable retention (default 30 days raw video)
- RBAC: instructors only see their school’s learners/sessions

### Out of scope (MVP)

- Real-time in-car alerts
- iOS public launch
- Insurance / fleet APIs
- Gamification, leaderboards
- Custom dashcam hardware integration (SSID field stored; manual file association for pilot)
- OBD / CAN bus
- Public app store listing
- Automated deletion/export self-service (roadmap hooks only)

---

## 4. Functional requirements

### FR-1 Authentication

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-1.1 | Instructor logs in with email + password over HTTPS | P0 |
| FR-1.2 | JWT access token (short-lived) + refresh token (optional MVP: access-only with 8h expiry) | P0 |
| FR-1.3 | `GET /me` returns user id, role, driving_school_id, display name | P0 |
| FR-1.4 | Passwords stored with bcrypt/argon2; min 10 characters | P0 |
| FR-1.5 | School admin and Verve admin roles use same login; route guards by role | P1 |

### FR-2 Learner management

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-2.1 | Instructor lists learners assigned to them (or school) | P0 |
| FR-2.2 | Instructor creates learner: name, optional phone/email | P0 |
| FR-2.3 | Learner `consent_status`: `pending`, `granted`, `revoked` | P0 |
| FR-2.4 | Recording blocked unless `consent_status = granted` | P0 |
| FR-2.5 | Consent capture: timestamp, method (`in_app`, `paper_logged`), instructor id | P0 |

### FR-3 Session lifecycle

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-3.1 | Instructor selects learner + vehicle, starts session | P0 |
| FR-3.2 | Session `status` enum: `created` → `recording` → `uploading` → `processing` → `complete` \| `failed` | P0 |
| FR-3.3 | End session sets `end_time`, transitions to `uploading` | P0 |
| FR-3.4 | App captures phone GPS + accelerometer at 1–5 Hz during recording (configurable) | P0 |
| FR-3.5 | App associates local files: `road_video`, `cabin_video`, `telemetry_json` | P0 |
| FR-3.6 | Instructor can add text notes after session (max 2000 chars) | P0 |
| FR-3.7 | Learner history lists past sessions with status and overall score | P1 |

**MVP assumption:** Video files are provided by instructor after lesson (dashcam export) or recorded in-app if device supports dual capture; minimum viable path is **manual file pick** for road/cabin MP4 plus automatic telemetry capture.

### FR-4 Upload

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-4.1 | `POST .../upload-init` returns presigned PUT URLs per file type | P0 |
| FR-4.2 | Client uploads directly to S3; no cloud credentials in app | P0 |
| FR-4.3 | `PATCH .../upload-complete` marks files complete; backend enqueues AI job | P0 |
| FR-4.4 | Upload progress shown per file and overall | P0 |
| FR-4.5 | Failed upload retry (exponential backoff, max 3 attempts per file) | P0 |
| FR-4.6 | Partial upload recoverable: re-init returns URLs for missing files only | P1 |

### FR-5 Processing and AI

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-5.1 | On upload complete, message sent to job queue (`session.process`) | P0 |
| FR-5.2 | Worker downloads media to ephemeral disk, runs pipeline, writes `AIEvent` + `SessionSummary` | P0 |
| FR-5.3 | Detection types (MVP): `distraction`, `harsh_braking`, `harsh_acceleration`, `tailgating`, `no_head_check` (experimental) | P0 |
| FR-5.4 | Each event: severity (`low`/`medium`/`high`), time offset, confidence, evidence JSON | P0 |
| FR-5.5 | Summary scores 0–100: overall, focus, smoothness, following_distance | P0 |
| FR-5.6 | Top 3 coaching points generated from events (template + LLM optional in v1.1; rule-based for MVP) | P0 |
| FR-5.7 | Processing failure sets session `failed` with `processing_error` code | P0 |
| FR-5.8 | User-facing copy: “Coaching support only — not a legal or test outcome.” | P0 |

**Detection thresholds (initial defaults, tunable via env):**

| Event | Input | Trigger |
|-------|--------|---------|
| Eyes off road | Cabin video | Head yaw/pitch away from road &gt;2s continuous |
| Harsh braking | Telemetry | Longitudinal decel &lt; -3.5 m/s² |
| Harsh acceleration | Telemetry | Longitudinal accel &gt; 2.5 m/s² |
| Tailgating | Road video | Estimated time gap &lt; 1.2s for &gt;3s |
| No head check | Cabin + route | No significant head turn 5s before turn (experimental, admin validation required) |

### FR-6 Feedback report (instructor app)

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-6.1 | Traffic-light presentation for scores (green ≥75, amber 50–74, red &lt;50) | P0 |
| FR-6.2 | Show max 3 coaching points, plain British English | P0 |
| FR-6.3 | Event list grouped by severity; tap shows time offset (mm:ss), not “confidence %” to users | P1 |
| FR-6.4 | Disclaimer footer on report screen | P0 |

### FR-7 Admin dashboard

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-7.1 | Pilot overview: sessions count, completion rate, avg processing time | P0 |
| FR-7.2 | Session list with filters (status, instructor, date) | P0 |
| FR-7.3 | Failed uploads and failed processing views | P0 |
| FR-7.4 | Processing queue depth and oldest job age | P0 |
| FR-7.5 | Instructor engagement: sessions per instructor per week | P1 |
| FR-7.6 | AI event validation: approve/reject/false_positive | P1 |
| FR-7.7 | Export pilot metrics CSV | P1 |

### FR-8 Privacy and retention

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-8.1 | Consent recorded before first recording per learner | P0 |
| FR-8.2 | Raw video retention default 30 days (`RETENTION_RAW_DAYS`) | P0 |
| FR-8.3 | Derived analytics retention default 365 days (`RETENTION_ANALYTICS_DAYS`) | P1 |
| FR-8.4 | Scheduled job marks media for deletion (S3 lifecycle + DB flag) | P1 |
| FR-8.5 | Audit log for admin access to session media metadata | P2 |

---

## 5. Non-functional requirements

| Category | Requirement |
|----------|-------------|
| **Availability** | 99% during pilot hours; graceful degradation if AI worker down (queue backlog visible) |
| **Performance** | API p95 &lt; 500ms excluding upload; report available within 15 min of upload for 30 min lesson (target) |
| **Security** | TLS everywhere; RBAC; signed URLs expire in 15 min; JWT in `Authorization: Bearer` |
| **Scalability** | Single school pilot: ≤20 instructors, ≤500 learners, ≤50 sessions/day |
| **Observability** | Sentry on mobile, API, worker; structured JSON logs with `session_id` correlation |
| **Accessibility** | Touch targets ≥44dp; sufficient contrast for traffic-light colours |
| **Localisation** | British English UI copy only for MVP |

---

## 6. User flows (happy path)

```mermaid
sequenceDiagram
    participant I as Instructor App
    participant API as FastAPI
    participant S3 as S3
    participant Q as SQS
    participant W as AI Worker

    I->>API: POST /auth/login
    API-->>I: JWT
    I->>API: GET /learners
    I->>API: POST /sessions (learner, vehicle)
    API-->>I: session_id, status=recording
    Note over I: Capture telemetry + videos
    I->>API: PATCH /sessions/{id}/end
    I->>API: POST /sessions/{id}/upload-init
    API-->>I: presigned URLs
    I->>S3: PUT files
    I->>API: PATCH /sessions/{id}/upload-complete
    API->>Q: enqueue process job
    Q->>W: consume job
    W->>S3: download
    W->>API: write events + summary
    I->>API: GET /sessions/{id}/summary
    API-->>I: scores + coaching points
```

---

## 7. Acceptance criteria (pilot sign-off)

1. Instructor can log in and see only their school’s learners.
2. Session cannot start without `consent_status = granted`.
3. Instructor can start and end a session; status transitions are correct in DB.
4. All three file types upload via presigned URLs; progress UI reflects state.
5. After upload complete, session enters `processing` and job appears in queue.
6. Within target time, session becomes `complete` with summary and ≤20 events.
7. Feedback screen shows 4 scores, events, and exactly 3 coaching points.
8. Instructor can save notes; notes persist on reload.
9. Admin sees failed uploads and processing failures within 5 minutes of occurrence.
10. Wrong instructor cannot access another instructor’s session (403).
11. Raw video retention config respected by lifecycle policy (documented).
12. Demo script runnable by non-engineer at driving school.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| Dashcam file format incompatible | Document supported codecs (H.264 MP4); validate on upload-init |
| Large uploads on mobile data | Wi‑Fi-only upload toggle; resume uploads |
| AI false positives damage trust | Admin validation UI; experimental label on `no_head_check` |
| GDPR challenge | Consent gate, retention config, DPA template for school |
| Processing too slow | Show honest ETA; scale worker concurrency |

---

## 9. MVP assumptions (explicit)

1. **One pilot driving school** (`driving_school_id` fixed or seeded); schema supports multi-school later.
2. **Vehicles** pre-seeded by admin; instructor picks from list.
3. **Video source:** Instructor selects MP4 files from dashcam export OR in-app recording if feasible; telemetry always from phone.
4. **No learner login** in MVP; learner views feedback through instructor device or future phase.
5. **Coaching copy** rule-based from event templates; optional OpenAI summarisation post-pilot.
6. **Queue:** AWS SQS in prod; Redis/RQ acceptable for local dev.
7. **Admin dashboard:** Next.js 14 App Router, separate deployable, shares API.

---

## 10. Roadmap hooks (post-MVP, not built now)

- Learner mobile read-only app
- DSAR export and erasure API
- iOS build
- Real-time coaching
- Instructor calibration workshops mode
- Webhook to school MIS
