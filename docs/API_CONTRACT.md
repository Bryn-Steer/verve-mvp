# Verve MVP — API Contract

**Version:** 1.0  
**Base URL:** `https://api.verve.example.com/v1` (local: `http://localhost:8000/v1`)  
**Format:** JSON (`application/json`)  
**Auth:** `Authorization: Bearer <access_token>`

---

## 1. Global conventions

### 1.1 Errors

```json
{
  "error": {
    "code": "CONSENT_REQUIRED",
    "message": "Learner consent must be granted before starting a session.",
    "details": {}
  }
}
```

| HTTP | When |
|------|------|
| 400 | Validation error |
| 401 | Missing/invalid token |
| 403 | RBAC denial |
| 404 | Resource not found (or hidden as 404) |
| 409 | Invalid state transition |
| 422 | Pydantic validation |
| 500 | Server error |

### 1.2 Pagination

Query params: `page` (default 1), `page_size` (default 20, max 100).

```json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 42
}
```

### 1.3 IDs

All resource IDs are UUID strings.

### 1.4 Timestamps

ISO 8601 UTC, e.g. `"2026-05-17T14:30:00Z"`.

---

## 2. Authentication

### POST `/auth/login`

**Auth:** None

**Request:**

```json
{
  "email": "instructor@pilot-school.co.uk",
  "password": "secure-password-here"
}
```

**Response 200:**

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 28800,
  "user": {
    "id": "uuid",
    "email": "instructor@pilot-school.co.uk",
    "full_name": "Jane Smith",
    "role": "instructor",
    "driving_school_id": "uuid"
  }
}
```

**Errors:** `401 INVALID_CREDENTIALS`

---

### GET `/me`

**Auth:** Required

**Response 200:**

```json
{
  "id": "uuid",
  "email": "instructor@pilot-school.co.uk",
  "full_name": "Jane Smith",
  "role": "instructor",
  "driving_school_id": "uuid",
  "driving_school_name": "Pilot Driving School"
}
```

---

## 3. Learners

### GET `/learners`

**Auth:** Instructor, school_admin, verve_admin  
**Scope:** Instructors see own learners; admins see all in school.

**Query:** `consent_status` (optional), `q` (name search)

**Response 200:**

```json
{
  "items": [
    {
      "id": "uuid",
      "full_name": "Alex Taylor",
      "consent_status": "granted",
      "instructor_id": "uuid",
      "session_count": 5,
      "last_session_at": "2026-05-16T11:00:00Z",
      "created_at": "2026-04-01T09:00:00Z"
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 1
}
```

---

### POST `/learners`

**Auth:** Instructor+

**Request:**

```json
{
  "full_name": "Alex Taylor",
  "email": null,
  "phone": null
}
```

**Response 201:** Learner object (same shape as list item).

---

### GET `/learners/{learner_id}`

**Response 200:** Learner object + `consent_history` array (last 5 records).

---

### POST `/learners/{learner_id}/consent`

**Auth:** Instructor+

**Request:**

```json
{
  "status": "granted",
  "method": "in_app",
  "notes": null
}
```

**Response 200:**

```json
{
  "learner_id": "uuid",
  "consent_status": "granted",
  "consent_record_id": "uuid",
  "recorded_at": "2026-05-17T14:00:00Z"
}
```

**Side effect:** Updates `learner_profiles.consent_status`.

---

## 4. Vehicles

### GET `/vehicles`

**Auth:** Required (any role in school)

**Response 200:**

```json
{
  "items": [
    {
      "id": "uuid",
      "registration": "AB12 CDE",
      "car_id": "CAR-03",
      "dashcam_ssid": "DASH-CAR03",
      "is_active": true
    }
  ]
}
```

---

## 5. Sessions

### POST `/sessions`

**Auth:** Instructor+

**Request:**

```json
{
  "learner_id": "uuid",
  "vehicle_id": "uuid"
}
```

**Validation:**

- Learner `consent_status` must be `granted` → else `409 CONSENT_REQUIRED`
- Learner must belong to instructor (or same school for admin)

**Response 201:**

```json
{
  "id": "uuid",
  "learner_id": "uuid",
  "instructor_id": "uuid",
  "vehicle_id": "uuid",
  "status": "recording",
  "upload_status": "pending",
  "processing_status": "pending",
  "start_time": "2026-05-17T14:30:00Z",
  "end_time": null
}
```

---

### PATCH `/sessions/{session_id}/end`

**Auth:** Session instructor or admin

**Request:**

```json
{
  "end_time": "2026-05-17T15:00:00Z"
}
```

If omitted, server uses `now()`.

**Response 200:**

```json
{
  "id": "uuid",
  "status": "uploading",
  "end_time": "2026-05-17T15:00:00Z",
  "duration_seconds": 1800
}
```

**Errors:** `409 INVALID_SESSION_STATE` if not `recording`

---

### POST `/sessions/{session_id}/upload-init`

**Auth:** Session instructor

**Request:**

```json
{
  "files": [
    {
      "file_type": "road_video",
      "content_type": "video/mp4",
      "byte_size": 524288000,
      "checksum_sha256": "optional-hex"
    },
    {
      "file_type": "cabin_video",
      "content_type": "video/mp4",
      "byte_size": 524288000
    },
    {
      "file_type": "telemetry_json",
      "content_type": "application/json",
      "byte_size": 102400
    }
  ]
}
```

**Response 200:**

```json
{
  "session_id": "uuid",
  "expires_at": "2026-05-17T15:15:00Z",
  "uploads": [
    {
      "file_type": "road_video",
      "media_file_id": "uuid",
      "s3_key": "schools/{school_id}/sessions/{session_id}/road_video.mp4",
      "upload_url": "https://s3.amazonaws.com/bucket/...?X-Amz-Signature=...",
      "method": "PUT",
      "headers": {
        "Content-Type": "video/mp4"
      }
    }
  ]
}
```

**Notes:**

- Re-call for failed files only; existing `complete` files unchanged.
- Mock mode (dev): `upload_url` may point to MinIO.

---

### PATCH `/sessions/{session_id}/upload-complete`

**Auth:** Session instructor

**Request:**

```json
{
  "files": [
    {
      "file_type": "road_video",
      "etag": "\"abc123\""
    },
    {
      "file_type": "cabin_video",
      "etag": "\"def456\""
    },
    {
      "file_type": "telemetry_json",
      "etag": "\"ghi789\""
    }
  ]
}
```

**Response 200:**

```json
{
  "id": "uuid",
  "status": "processing",
  "upload_status": "complete",
  "processing_status": "queued"
}
```

**Side effects:**

- Verify all three `media_files` marked complete (HEAD S3 optional).
- Enqueue SQS message: `{"session_id":"uuid","pipeline_version":"1.0.0"}`.

**Errors:** `409 INCOMPLETE_UPLOAD` if any file missing

---

### GET `/sessions/{session_id}`

**Auth:** Instructor (own), school_admin, verve_admin

**Response 200:**

```json
{
  "id": "uuid",
  "learner": {
    "id": "uuid",
    "full_name": "Alex Taylor"
  },
  "vehicle": {
    "id": "uuid",
    "registration": "AB12 CDE"
  },
  "instructor_id": "uuid",
  "status": "processing",
  "upload_status": "complete",
  "processing_status": "running",
  "processing_error": null,
  "start_time": "2026-05-17T14:30:00Z",
  "end_time": "2026-05-17T15:00:00Z",
  "duration_seconds": 1800,
  "media_files": [
    {
      "file_type": "road_video",
      "upload_status": "complete",
      "byte_size": 524288000
    }
  ],
  "has_summary": false
}
```

---

### GET `/sessions/{session_id}/summary`

**Auth:** Same as session GET

**Response 200 (complete):**

```json
{
  "session_id": "uuid",
  "status": "complete",
  "scores": {
    "overall": 72,
    "focus": 65,
    "smoothness": 80,
    "following_distance": 74
  },
  "top_coaching_points": [
    "Keep your eyes on the road for longer stretches.",
    "Ease into stops a little earlier.",
    "Leave a bit more space in stop-start traffic."
  ],
  "events": [
    {
      "id": "uuid",
      "event_type": "distraction",
      "severity": "medium",
      "start_offset_sec": 320.5,
      "end_offset_sec": 324.0,
      "display_label": "Eyes off road",
      "validation_status": null
    }
  ],
  "disclaimer": "Coaching support only. This is not a driving test result or legal assessment."
}
```

**Response 202 (still processing):**

```json
{
  "session_id": "uuid",
  "status": "processing",
  "processing_status": "running",
  "message": "Your lesson report is still being prepared."
}
```

---

### GET `/sessions`

**Auth:** Instructor+

**Query:** `learner_id`, `status`, `from`, `to`, `page`, `page_size`

**Response 200:** Paginated session list (summary fields if complete).

---

### PUT `/sessions/{session_id}/notes`

**Auth:** Session instructor

**Request:**

```json
{
  "body": "Good progress on roundabouts. Work on mirror checks next time."
}
```

**Response 200:**

```json
{
  "session_id": "uuid",
  "body": "Good progress on roundabouts...",
  "updated_at": "2026-05-17T16:00:00Z"
}
```

---

## 6. Admin endpoints

**Prefix:** `/admin`  
**Auth:** `school_admin` or `verve_admin` (some actions verve_admin only)

### GET `/admin/sessions`

**Query:** `status`, `upload_status`, `processing_status`, `instructor_id`, `from`, `to`, `page`, `page_size`

**Response 200:**

```json
{
  "items": [
    {
      "id": "uuid",
      "learner_name": "Alex Taylor",
      "instructor_name": "Jane Smith",
      "status": "failed",
      "upload_status": "failed",
      "processing_status": "failed",
      "processing_error": "INVALID_MEDIA",
      "start_time": "2026-05-17T14:30:00Z"
    }
  ],
  "page": 1,
  "page_size": 20,
  "total": 3
}
```

---

### GET `/admin/metrics`

**Query:** `from`, `to` (default last 30 days)

**Response 200:**

```json
{
  "period": {
    "from": "2026-04-17T00:00:00Z",
    "to": "2026-05-17T23:59:59Z"
  },
  "sessions": {
    "total": 120,
    "complete": 98,
    "failed": 5,
    "in_progress": 17,
    "completion_rate": 0.817
  },
  "uploads": {
    "failed_count": 4,
    "partial_count": 2
  },
  "processing": {
    "queue_depth": 3,
    "oldest_queued_minutes": 12,
    "avg_processing_minutes": 8.5,
    "failed_count": 5
  },
  "engagement": {
    "active_instructors": 8,
    "sessions_per_instructor_avg": 15.0
  },
  "ai_quality": {
    "events_total": 450,
    "validated_count": 40,
    "false_positive_rate": 0.15
  }
}
```

---

### GET `/admin/processing-queue`

**Response 200:**

```json
{
  "items": [
    {
      "session_id": "uuid",
      "learner_name": "Alex Taylor",
      "processing_status": "running",
      "queued_at": "2026-05-17T15:05:00Z",
      "wait_minutes": 14
    }
  ]
}
```

---

### GET `/admin/failed-uploads`

**Response 200:** List of `media_files` with session context.

---

### GET `/admin/ai-events`

**Query:** `event_type`, `validation_status` (`unvalidated`, `confirmed`, `false_positive`), `page`

**Response 200:** Events with session/learner metadata.

---

### POST `/admin/ai-events/{event_id}/validate`

**Auth:** `verve_admin` (school_admin read-only in MVP)

**Request:**

```json
{
  "verdict": "false_positive",
  "notes": "Driver was adjusting mirror, not distraction."
}
```

**Response 200:**

```json
{
  "ai_event_id": "uuid",
  "verdict": "false_positive",
  "validated_at": "2026-05-17T18:00:00Z"
}
```

---

### GET `/admin/export/metrics`

**Query:** `from`, `to`, `format` (`csv` only MVP)

**Response 200:** `text/csv` attachment

**Columns:** `date`, `sessions_total`, `sessions_complete`, `upload_failures`, `processing_failures`, `avg_overall_score`, `active_instructors`

---

## 7. Health

### GET `/health`

**Auth:** None

```json
{ "status": "ok", "version": "1.0.0" }
```

### GET `/health/ready`

Checks DB connectivity.

---

## 8. OpenAPI

Generate from FastAPI:

```bash
cd apps/api && uvicorn app.main:app --reload
# Open http://localhost:8000/openapi.json
```

Export committed artifact: `docs/openapi/v1.openapi.json` (generated in CI).

---

## 9. Webhooks (roadmap, not MVP)

`POST /webhooks/session-complete` — document interface only; not implemented.

---

## 10. Rate limits (pilot)

| Endpoint | Limit |
|----------|-------|
| `/auth/login` | 10/min per IP |
| Upload init | 30/hour per session |
| General API | 300/min per user |

Return `429` with `Retry-After` header.

---

## 11. Security checklist for implementers

- [ ] Never return presigned URLs in list endpoints
- [ ] Filter every session query by `driving_school_id` from JWT
- [ ] Instructors: `instructor_id = current_user.id` unless admin
- [ ] Validate session state before PATCH transitions
- [ ] Log admin access to `audit_logs`
- [ ] Strip `processing_error_detail` from instructor responses
