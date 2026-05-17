# Verve MVP — Database Schema

**Version:** 1.0  
**Database:** PostgreSQL 16  
**ORM:** SQLAlchemy 2.x + Alembic migrations

---

## 1. Conventions

- Primary keys: `UUID` (`gen_random_uuid()`).
- Timestamps: `TIMESTAMPTZ`, always UTC in application layer.
- Soft delete: not used in MVP; use `revoked` statuses instead.
- Naming: `snake_case` tables and columns.
- Indexes: all foreign keys indexed; composite indexes for list queries documented below.

---

## 2. ER diagram

```mermaid
erDiagram
    driving_schools ||--o{ users : employs
    driving_schools ||--o{ vehicles : owns
    driving_schools ||--o{ learner_profiles : enrolls
    users ||--o{ learner_profiles : instructs
    users ||--o{ sessions : instructs
    learner_profiles ||--o{ sessions : attends
    vehicles ||--o{ sessions : used_in
    sessions ||--o{ telemetry_points : has
    sessions ||--o{ media_files : has
    sessions ||--o{ ai_events : has
    sessions ||--|{ session_summaries : has
    sessions ||--o| instructor_notes : has
    learner_profiles ||--o{ consent_records : has
    ai_events ||--o{ ai_event_validations : has
    users ||--o{ ai_event_validations : validates

    driving_schools {
        uuid id PK
        text name
        text pilot_code
        timestamptz created_at
    }

    users {
        uuid id PK
        uuid driving_school_id FK
        text email UK
        text password_hash
        text role
        text full_name
        bool is_active
        timestamptz created_at
    }

    learner_profiles {
        uuid id PK
        uuid driving_school_id FK
        uuid instructor_id FK
        text full_name
        text consent_status
        timestamptz created_at
    }

    vehicles {
        uuid id PK
        uuid driving_school_id FK
        text registration
        text car_id
        text dashcam_ssid
        bool is_active
    }

    sessions {
        uuid id PK
        uuid learner_id FK
        uuid instructor_id FK
        uuid vehicle_id FK
        timestamptz start_time
        timestamptz end_time
        text status
        text upload_status
        text processing_status
        text processing_error
        text pipeline_version
    }

    media_files {
        uuid id PK
        uuid session_id FK
        text file_type
        text s3_key
        bigint byte_size
        text checksum_sha256
        text upload_status
        timestamptz uploaded_at
    }

    telemetry_points {
        uuid id PK
        uuid session_id FK
        timestamptz recorded_at
        double lat
        double lon
        double speed_mps
        double accel_x
        double accel_y
        double accel_z
    }

    ai_events {
        uuid id PK
        uuid session_id FK
        text event_type
        text severity
        float start_offset_sec
        float end_offset_sec
        float confidence
        jsonb evidence
    }

    session_summaries {
        uuid id PK
        uuid session_id FK UK
        smallint overall_score
        smallint focus_score
        smallint smoothness_score
        smallint following_distance_score
        jsonb top_coaching_points
        timestamptz created_at
    }
```

---

## 3. Table definitions

### 3.1 `driving_schools`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK, default `gen_random_uuid()` | |
| `name` | `VARCHAR(255)` | NOT NULL | |
| `pilot_code` | `VARCHAR(64)` | UNIQUE, NULL | Optional external reference |
| `settings` | `JSONB` | NOT NULL, default `'{}'` | Retention overrides per school |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

**`settings` JSON example:**

```json
{
  "retention_raw_days": 30,
  "retention_analytics_days": 365
}
```

---

### 3.2 `users`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `driving_school_id` | `UUID` | FK → `driving_schools`, NOT NULL | |
| `email` | `VARCHAR(255)` | NOT NULL | |
| `password_hash` | `VARCHAR(255)` | NOT NULL | bcrypt |
| `role` | `VARCHAR(32)` | NOT NULL | `instructor`, `school_admin`, `verve_admin` |
| `full_name` | `VARCHAR(255)` | NOT NULL | |
| `is_active` | `BOOLEAN` | NOT NULL, default `true` | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |
| `last_login_at` | `TIMESTAMPTZ` | NULL | |

**Indexes:**

- `UNIQUE (email)`
- `INDEX (driving_school_id, role)`

---

### 3.3 `learner_profiles`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `driving_school_id` | `UUID` | FK, NOT NULL | |
| `instructor_id` | `UUID` | FK → `users`, NOT NULL | Primary instructor |
| `full_name` | `VARCHAR(255)` | NOT NULL | |
| `email` | `VARCHAR(255)` | NULL | Optional |
| `phone` | `VARCHAR(32)` | NULL | Optional |
| `consent_status` | `VARCHAR(16)` | NOT NULL, default `'pending'` | `pending`, `granted`, `revoked` |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

**Indexes:**

- `INDEX (instructor_id, consent_status)`
- `INDEX (driving_school_id, full_name)`

---

### 3.4 `consent_records`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `learner_id` | `UUID` | FK → `learner_profiles`, NOT NULL | |
| `status` | `VARCHAR(16)` | NOT NULL | `granted`, `revoked` |
| `method` | `VARCHAR(32)` | NOT NULL | `in_app`, `paper_logged` |
| `recorded_by_user_id` | `UUID` | FK → `users`, NOT NULL | |
| `recorded_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |
| `notes` | `TEXT` | NULL | e.g. paper ref number |

**Indexes:** `INDEX (learner_id, recorded_at DESC)`

---

### 3.5 `vehicles`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `driving_school_id` | `UUID` | FK, NOT NULL | |
| `registration` | `VARCHAR(16)` | NOT NULL | UK plate |
| `car_id` | `VARCHAR(64)` | NULL | Internal fleet id |
| `dashcam_ssid` | `VARCHAR(64)` | NULL | For pilot documentation |
| `is_active` | `BOOLEAN` | NOT NULL, default `true` | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

**Indexes:** `UNIQUE (driving_school_id, registration)`

---

### 3.6 `sessions`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `driving_school_id` | `UUID` | FK, NOT NULL | Denormalised for RBAC queries |
| `learner_id` | `UUID` | FK, NOT NULL | |
| `instructor_id` | `UUID` | FK → `users`, NOT NULL | |
| `vehicle_id` | `UUID` | FK, NOT NULL | |
| `start_time` | `TIMESTAMPTZ` | NOT NULL | Set at create |
| `end_time` | `TIMESTAMPTZ` | NULL | Set on end |
| `status` | `VARCHAR(24)` | NOT NULL | See enum below |
| `upload_status` | `VARCHAR(24)` | NOT NULL, default `'pending'` | |
| `processing_status` | `VARCHAR(24)` | NOT NULL, default `'pending'` | |
| `processing_error` | `VARCHAR(64)` | NULL | Machine code |
| `processing_error_detail` | `TEXT` | NULL | Internal only |
| `pipeline_version` | `VARCHAR(32)` | NULL | Set when processing starts |
| `duration_seconds` | `INTEGER` | NULL | Computed on end |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

**`status` enum:** `created`, `recording`, `uploading`, `processing`, `complete`, `failed`

**`upload_status` enum:** `pending`, `partial`, `complete`, `failed`

**`processing_status` enum:** `pending`, `queued`, `running`, `complete`, `failed`

**Indexes:**

- `INDEX (instructor_id, start_time DESC)`
- `INDEX (learner_id, start_time DESC)`
- `INDEX (driving_school_id, status, start_time DESC)`
- `INDEX (status, processing_status)` — admin queue

---

### 3.7 `media_files`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `session_id` | `UUID` | FK, NOT NULL | |
| `file_type` | `VARCHAR(32)` | NOT NULL | `road_video`, `cabin_video`, `telemetry_json` |
| `s3_key` | `VARCHAR(512)` | NOT NULL | |
| `content_type` | `VARCHAR(128)` | NOT NULL | e.g. `video/mp4` |
| `byte_size` | `BIGINT` | NULL | From client init |
| `checksum_sha256` | `VARCHAR(64)` | NULL | Optional |
| `upload_status` | `VARCHAR(16)` | NOT NULL, default `'pending'` | `pending`, `uploading`, `complete`, `failed` |
| `etag` | `VARCHAR(128)` | NULL | From S3 |
| `retention_delete_after` | `TIMESTAMPTZ` | NULL | Set on upload complete |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |
| `uploaded_at` | `TIMESTAMPTZ` | NULL | |

**Indexes:**

- `UNIQUE (session_id, file_type)` — one row per type per session
- `INDEX (upload_status)` — failed upload admin view

---

### 3.8 `telemetry_points`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `session_id` | `UUID` | FK, NOT NULL | |
| `recorded_at` | `TIMESTAMPTZ` | NOT NULL | |
| `lat` | `DOUBLE PRECISION` | NULL | |
| `lon` | `DOUBLE PRECISION` | NULL | |
| `speed_mps` | `DOUBLE PRECISION` | NULL | Metres per second |
| `accel_x` | `DOUBLE PRECISION` | NULL | m/s² device frame |
| `accel_y` | `DOUBLE PRECISION` | NULL | |
| `accel_z` | `DOUBLE PRECISION` | NULL | |

**Indexes:** `INDEX (session_id, recorded_at)`

**MVP note:** Bulk insert from worker after parsing `telemetry_json` upload. API may accept batch POST in v1.1; MVP ingests via worker only.

---

### 3.9 `ai_events`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `session_id` | `UUID` | FK, NOT NULL | |
| `event_type` | `VARCHAR(32)` | NOT NULL | See master prompt types |
| `severity` | `VARCHAR(8)` | NOT NULL | `low`, `medium`, `high` |
| `start_offset_sec` | `REAL` | NOT NULL | From session start |
| `end_offset_sec` | `REAL` | NOT NULL | |
| `confidence` | `REAL` | NOT NULL | 0.0–1.0 |
| `evidence` | `JSONB` | NOT NULL, default `'{}'` | Bounding boxes, values |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

**`event_type` values:** `distraction`, `harsh_braking`, `harsh_acceleration`, `tailgating`, `no_head_check`

**Indexes:** `INDEX (session_id, start_offset_sec)`

**`evidence` example:**

```json
{
  "max_decel_ms2": -4.2,
  "frame_index": 1842,
  "head_yaw_deg": 38.5,
  "time_gap_sec": 0.9
}
```

---

### 3.10 `ai_event_validations` (admin)

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `ai_event_id` | `UUID` | FK, UNIQUE | One validation per event |
| `validator_user_id` | `UUID` | FK → `users` | |
| `verdict` | `VARCHAR(24)` | NOT NULL | `confirmed`, `false_positive`, `uncertain` |
| `notes` | `TEXT` | NULL | |
| `validated_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

---

### 3.11 `session_summaries`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `session_id` | `UUID` | FK, UNIQUE, NOT NULL | |
| `overall_score` | `SMALLINT` | NOT NULL | 0–100 |
| `focus_score` | `SMALLINT` | NOT NULL | |
| `smoothness_score` | `SMALLINT` | NOT NULL | |
| `following_distance_score` | `SMALLINT` | NOT NULL | |
| `top_coaching_points` | `JSONB` | NOT NULL | Array of 3 strings |
| `event_counts` | `JSONB` | NOT NULL, default `'{}'` | By type/severity |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

**`top_coaching_points` example:**

```json
[
  "Try to keep your eyes on the road for longer stretches — a few moments of looking away added up on this lesson.",
  "Ease into stops earlier; one braking moment was sharper than ideal.",
  "Leave a bit more space behind the car in front when traffic is stop-start."
]
```

---

### 3.12 `instructor_notes`

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `session_id` | `UUID` | FK, UNIQUE, NOT NULL | One note doc per session |
| `instructor_id` | `UUID` | FK, NOT NULL | |
| `body` | `TEXT` | NOT NULL | Max 2000 enforced in API |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

---

### 3.13 `audit_logs` (minimal MVP)

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | `UUID` | PK | |
| `actor_user_id` | `UUID` | FK, NULL | |
| `action` | `VARCHAR(64)` | NOT NULL | e.g. `admin.view_session` |
| `resource_type` | `VARCHAR(32)` | NOT NULL | |
| `resource_id` | `UUID` | NOT NULL | |
| `metadata` | `JSONB` | default `'{}'` | |
| `created_at` | `TIMESTAMPTZ` | NOT NULL, default `now()` | |

**Index:** `INDEX (created_at DESC)`

---

## 4. Enum reference (application-level)

```python
class UserRole(str, Enum):
    INSTRUCTOR = "instructor"
    SCHOOL_ADMIN = "school_admin"
    VERVE_ADMIN = "verve_admin"

class ConsentStatus(str, Enum):
    PENDING = "pending"
    GRANTED = "granted"
    REVOKED = "revoked"

class SessionStatus(str, Enum):
    CREATED = "created"
    RECORDING = "recording"
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETE = "complete"
    FAILED = "failed"
```

---

## 5. Seed data (pilot)

```sql
-- Example: one school, one instructor, two learners, one vehicle
INSERT INTO driving_schools (id, name, pilot_code)
VALUES ('11111111-1111-1111-1111-111111111111', 'Pilot Driving School', 'PILOT-001');

-- Password: change on first login (bcrypt hash generated by app seed script)
```

Use `apps/api/scripts/seed_pilot.py` to generate bcrypt hash and consistent UUIDs.

---

## 6. Migration order

1. `driving_schools`
2. `users`
3. `learner_profiles`, `consent_records`
4. `vehicles`
5. `sessions`
6. `media_files`
7. `telemetry_points`
8. `ai_events`, `ai_event_validations`
9. `session_summaries`, `instructor_notes`
10. `audit_logs`

---

## 7. Query patterns (implementation hints)

| Screen | Query |
|--------|-------|
| Learner list | `SELECT * FROM learner_profiles WHERE instructor_id = :id ORDER BY full_name` |
| Session detail | Join `sessions`, `session_summaries`, `learner_profiles`, `vehicles` |
| Failed uploads | `media_files WHERE upload_status = 'failed' AND created_at > now() - interval '7 days'` |
| Processing queue | `sessions WHERE status = 'processing' AND processing_status IN ('queued','running') ORDER BY updated_at` |
| Admin metrics | Aggregate `sessions` by `status`, `date_trunc('day', start_time)` |

---

## 8. Retention implementation

On `upload-complete` for video types:

```sql
UPDATE media_files
SET retention_delete_after = now() + (settings.retention_raw_days || ' days')::interval
FROM sessions s
JOIN driving_schools ds ON ds.id = s.driving_school_id
WHERE media_files.session_id = s.id
  AND media_files.file_type IN ('road_video', 'cabin_video');
```

Daily cron sets `upload_status = 'expired'` after S3 lifecycle deletion (or worker verifies HEAD 404).
