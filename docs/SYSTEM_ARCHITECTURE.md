# Verve MVP — System Architecture

**Version:** 1.0  
**Stack:** Expo (TypeScript) · FastAPI · PostgreSQL · Python AI worker · Next.js admin · S3 · SQS

---

## 1. Architecture goals

- **Pilot-safe:** Auth, RBAC, audit-friendly session metadata from day one.
- **Modular:** API, worker, and admin deploy independently.
- **Upload-efficient:** Large binaries never pass through API servers.
- **Replaceable AI:** Worker reads versioned pipeline config; detection modules swappable.
- **AWS-ready:** Local Docker compose mirrors prod services (Postgres, MinIO, ElasticMQ/Redis).

---

## 2. Logical architecture

```mermaid
flowchart TB
    subgraph clients [Clients]
        MA[Expo Instructor App<br/>Android]
        AD[Next.js Admin Dashboard]
    end

    subgraph edge [Edge]
        ALB[HTTPS Load Balancer / API Gateway]
    end

    subgraph api_layer [Application Layer]
        API[FastAPI API Service]
    end

    subgraph data [Data Layer]
        PG[(PostgreSQL)]
        S3[(S3 / MinIO)]
        Q[[SQS / Job Queue]]
    end

    subgraph compute [Async Compute]
        W[Python AI Worker]
    end

    subgraph obs [Observability]
        SEN[Sentry]
        CW[CloudWatch / Logs]
    end

    MA -->|JWT REST| ALB --> API
    AD -->|JWT REST| ALB --> API
    MA -->|Presigned PUT| S3
    API --> PG
    API --> S3
    API -->|enqueue| Q
    Q --> W
    W --> S3
    W --> PG
    API --> SEN
    W --> SEN
    MA --> SEN
```

---

## 3. Repository layout (target)

```
verve-mvp/
├── apps/
│   ├── mobile/                 # Expo React Native
│   ├── admin/                  # Next.js dashboard
│   └── api/                    # FastAPI
├── workers/
│   └── ai-pipeline/            # Python worker
├── packages/
│   └── shared-types/           # Optional: OpenAPI-generated TS types
├── infra/
│   ├── docker/
│   │   ├── docker-compose.yml
│   │   └── Dockerfile.api
│   └── terraform/              # Later: ECS, RDS, S3, SQS
├── docs/
└── .github/workflows/
```

---

## 4. Service responsibilities

### 4.1 Mobile app (Expo)

| Concern | Implementation |
|---------|----------------|
| Auth | SecureStore for JWT; axios/fetch client with interceptor |
| Session state machine | Local store mirrors server `status` |
| Telemetry | `expo-location` + `expo-sensors` (Accelerometer) sampled to JSON file |
| Media | Document picker for dashcam MP4s; optional `expo-camera` later |
| Upload | `upload-init` → parallel PUT to presigned URLs → `upload-complete` |
| Polling | `GET /sessions/{id}` every 10s while `processing` |
| Offline | Queue upload retries; block “complete” until server ack |

### 4.2 API service (FastAPI)

| Module | Responsibility |
|--------|----------------|
| `auth` | Login, JWT issue/validate, password hash |
| `users` | `/me`, role resolution |
| `learners` | CRUD, consent updates |
| `vehicles` | List by school |
| `sessions` | Create, end, status, upload orchestration |
| `summaries` | Read-only summary + events for instructor |
| `admin` | Metrics, session list, AI validation |
| `storage` | Presigned URL generation (boto3) |
| `jobs` | SQS publish on upload complete |
| `retention` | Cron endpoint or scheduled task trigger (MVP: daily) |

**API does not:** transcode video, run CV models, or stream upload bodies.

### 4.3 AI worker (Python)

| Stage | Action |
|-------|--------|
| 1 | Pull job `{ session_id }` from queue |
| 2 | Set `processing_status = running` |
| 3 | Download `road_video`, `cabin_video`, `telemetry_json` from S3 |
| 4 | Parse telemetry → harsh accel/brake events |
| 5 | Sample cabin frames → MediaPipe head pose → distraction events |
| 6 | Sample road frames → YOLO vehicles → tailgating events |
| 7 | (Experimental) head check heuristic |
| 8 | Aggregate scores + top 3 coaching points |
| 9 | Persist `ai_events`, `session_summaries`; set `status = complete` |
| 10 | On failure: `status = failed`, `processing_error` |

Worker idempotency: if summary exists for `session_id`, skip or overwrite per `PIPELINE_VERSION`.

### 4.4 Admin dashboard (Next.js)

- Server Components for lists; Client Components for filters/charts.
- Auth: same JWT; store in httpOnly cookie via BFF route or localStorage for MVP (prefer BFF in prod).
- Calls `/admin/*` endpoints only.

---

## 5. Session state machine

```mermaid
stateDiagram-v2
    [*] --> created: POST /sessions
    created --> recording: instructor starts capture
    recording --> uploading: PATCH /end
    uploading --> processing: upload-complete + job enqueued
    processing --> complete: worker success
    processing --> failed: worker error
    uploading --> failed: upload abandoned timeout
    complete --> [*]
    failed --> uploading: retry upload (manual)
```

**`upload_status`** (parallel): `pending` | `partial` | `complete` | `failed`  
**`processing_status`**: `queued` | `running` | `complete` | `failed`

---

## 6. Upload flow (detailed)

```mermaid
sequenceDiagram
    participant App
    participant API
    participant S3

    App->>API: POST /sessions/{id}/upload-init<br/>{files: [{type, size, checksum}]}
    API->>API: Create media_files rows (pending)
    API->>API: Generate presigned PUT per s3_key
    API-->>App: urls[], expires_at
    par Parallel upload
        App->>S3: PUT road_video
        App->>S3: PUT cabin_video
        App->>S3: PUT telemetry_json
    end
    App->>API: PATCH /upload-complete<br/>{files: [{type, etag}]}
    API->>API: Verify HEAD on S3 (optional MVP)
    API->>API: upload_status=complete, status=processing
    API->>Queue: SendMessage(session_id)
```

**S3 key pattern:**

```
s3://{bucket}/schools/{school_id}/sessions/{session_id}/{file_type}.{ext}
```

---

## 7. AI pipeline architecture

```mermaid
flowchart LR
    subgraph inputs
        T[telemetry.json]
        C[cabin.mp4]
        R[road.mp4]
    end

    subgraph detectors
        TD[TelemetryDetector]
        HD[HeadPoseDetector<br/>MediaPipe]
        VD[VehicleGapDetector<br/>YOLOv8]
        HC[HeadCheckDetector<br/>experimental]
    end

    subgraph aggregate
        AG[EventAggregator]
        SC[ScoreCalculator]
        CP[CoachingPointGenerator]
    end

    T --> TD
    C --> HD
    C --> HC
    R --> VD
    TD --> AG
    HD --> AG
    VD --> AG
    HC --> AG
    AG --> SC --> CP
    CP --> DB[(PostgreSQL)]
```

**Frame sampling (MVP):** 2 FPS for CV on 30 min max lesson → ~3600 frames; process every 5th frame (0.4 FPS effective) to cap CPU.

**Pipeline config** (`workers/ai-pipeline/config.yaml`):

```yaml
pipeline_version: "1.0.0"
telemetry:
  harsh_brake_threshold_ms2: -3.5
  harsh_accel_threshold_ms2: 2.5
head_pose:
  distraction_min_seconds: 2.0
tailgating:
  min_time_gap_seconds: 1.2
  min_duration_seconds: 3.0
```

---

## 8. Security architecture

| Layer | Control |
|-------|---------|
| Transport | TLS 1.2+ |
| AuthN | JWT HS256 or RS256 (env `JWT_SECRET`) |
| AuthZ | Role + `driving_school_id` on every query |
| Storage | Private S3 bucket; presigned PUT/GET only |
| Secrets | AWS IAM roles (prod); `.env` local only |
| Passwords | bcrypt cost 12 |
| Admin | Separate `verve_admin` role for validation endpoints |

**RBAC matrix (simplified):**

| Resource | instructor | school_admin | verve_admin |
|----------|------------|--------------|-------------|
| Own learners | RW | R (school) | R |
| Own sessions | RW | R (school) | R |
| Admin metrics | — | R | R |
| AI validate | — | — | RW |

---

## 9. Deployment topology

### Local (Docker Compose)

| Service | Port | Image |
|---------|------|-------|
| api | 8000 | `verve-api` |
| postgres | 5432 | `postgres:16` |
| minio | 9000 | `minio/minio` |
| elasticmq | 9324 | `softwaremill/elasticmq-native` |
| worker | — | `verve-worker` |
| admin | 3000 | `verve-admin` |

### Production (pilot)

| Component | Target |
|-----------|--------|
| API | ECS Fargate (1–2 tasks) or single EC2 + Docker |
| Worker | ECS Fargate (GPU optional later; CPU for MVP) |
| DB | RDS PostgreSQL 16 |
| Storage | S3 + lifecycle rules |
| Queue | SQS standard queue + DLQ |
| Admin | Vercel or S3+CloudFront static |
| CDN | None for MVP |

---

## 10. Environment variables

| Variable | Service | Description |
|----------|---------|-------------|
| `DATABASE_URL` | API, worker | Postgres connection |
| `JWT_SECRET` | API | Signing key |
| `AWS_REGION` | API, worker | Region |
| `S3_BUCKET` | API, worker | Bucket name |
| `SQS_QUEUE_URL` | API, worker | Job queue |
| `RETENTION_RAW_DAYS` | API | Default 30 |
| `PRESIGN_EXPIRY_SECONDS` | API | Default 900 |
| `SENTRY_DSN` | All | Error tracking |
| `PIPELINE_VERSION` | worker | Idempotency tag |

---

## 11. Failure handling

| Failure | System behaviour |
|---------|------------------|
| Upload interrupted | App retries PUT; `media_files.upload_status=failed` per file |
| Upload never completes | Admin “failed uploads”; session stays `uploading` |
| Worker crash | SQS visibility timeout → retry; after 3 → DLQ, session `failed` |
| Corrupt video | Worker catches decode error → `processing_error=INVALID_MEDIA` |
| DB down | API 503; queue retains messages |

---

## 12. Observability

- **Correlation ID:** `X-Request-ID` on API; propagate to worker logs.
- **Metrics (pilot minimum):** `sessions_complete_total`, `processing_duration_seconds`, `upload_failures_total` — expose via `/admin/metrics` before Prometheus.
- **Sentry:** Tag `session_id`, `school_id`, `pipeline_version`.

---

## 13. Technology choices (locked for MVP)

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Mobile | Expo SDK 52+, TypeScript | Speed, OTA updates for pilot fixes |
| API | FastAPI + SQLAlchemy 2 + Alembic | Python parity with worker |
| DB | PostgreSQL 16 | JSONB for evidence, relational integrity |
| Queue | SQS (prod) / ElasticMQ (dev) | Managed retry + DLQ |
| AI | OpenCV, MediaPipe, Ultralytics YOLOv8n | Documented in master prompt |
| Admin | Next.js 14 + Tailwind | Fast CRUD UI, SSR for auth |

---

## 14. Evolution path (post-pilot)

- Extract `packages/shared-types` from OpenAPI for mobile/admin type safety.
- GPU worker pool for faster CV.
- Terraform full environment.
- Event-driven notifications (SNS → email instructor when report ready).
- Multi-tenant billing and school onboarding API.
