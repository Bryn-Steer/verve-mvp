# Verve MVP — Admin Dashboard Screens

**Platform:** Next.js 14 (App Router) · TypeScript · Tailwind CSS  
**Audience:** Driving school admin (`school_admin`) and Verve internal admin (`verve_admin`)  
**API base:** Same FastAPI `/v1/admin/*` endpoints

---

## 1. Application structure

```mermaid
flowchart LR
    subgraph public
        Login["/login"]
    end
    subgraph protected
        Overview["/"]
        Sessions["/sessions"]
        FailedUploads["/uploads/failed"]
        Queue["/processing"]
        Engagement["/engagement"]
        AIValidation["/ai-events"]
        Export["/export"]
    end
    Login --> Overview
```

**Layout:**

- Left sidebar navigation (collapsible on mobile)
- Top bar: school name, user menu, date range filter (global context)
- Content area max-width 1280px

**Auth flow:**

1. Login form → `POST /auth/login`
2. Store JWT (httpOnly cookie via Route Handler `app/api/auth/login/route.ts` recommended)
3. Middleware checks cookie on all `/` routes except `/login`
4. Role guard: `school_admin` cannot access AI validation write actions

---

## 2. Shared components

| Component | Purpose |
|-----------|---------|
| `DataTable` | Sortable columns, pagination |
| `StatusBadge` | Maps session/upload/processing status to colour |
| `DateRangePicker` | Updates URL search params `?from=&to=` |
| `MetricCard` | KPI number + delta + sparkline optional |
| `EmptyState` | Icon + message + action |
| `ConfirmDialog` | Destructive actions |
| `ExportButton` | Triggers CSV download |

**Status colours (align with mobile):**

| Status | Badge |
|--------|-------|
| `complete` | Green |
| `processing`, `uploading` | Blue |
| `failed` | Red |
| `recording` | Amber |

---

## 3. Screen specifications

### Screen 1 — Pilot overview (`/`)

| Field | Value |
|-------|-------|
| **API** | `GET /admin/metrics?from=&to=` |
| **Roles** | school_admin, verve_admin |

**Purpose:** Single-pane health check for the driving school pilot.

**Layout:**

**Row 1 — KPI cards (4):**

| Card | Metric | Source |
|------|--------|--------|
| Total sessions | `sessions.total` | metrics |
| Completion rate | `sessions.completion_rate` % | metrics |
| Failed uploads | `uploads.failed_count` | metrics |
| Queue depth | `processing.queue_depth` | metrics |

**Row 2 — Charts (2):**

- **Sessions per day** (bar, last 30 days) — derive from metrics extension or `GET /admin/sessions` aggregated client-side for MVP
- **Average overall score** (line) — requires daily aggregate endpoint or client aggregation

**Row 3 — Tables (2 columns):**

- **Recent failures** (5 rows): session id, learner, reason → link to session detail
- **Processing backlog** (5 rows): oldest jobs → link to queue screen

**Actions:**

- Quick link buttons: “View all sessions”, “Failed uploads”, “Export”

**Acceptance:**

- [ ] Date range changes refetch metrics
- [ ] Loads in &lt;2s on pilot data volume

---

### Screen 2 — Session list (`/sessions`)

| Field | Value |
|-------|-------|
| **API** | `GET /admin/sessions` |
| **Roles** | school_admin, verve_admin |

**Filters (URL params):**

- Status (`status`)
- Upload status (`upload_status`)
- Processing status (`processing_status`)
- Instructor (`instructor_id`)
- Date range (`from`, `to`)
- Search learner name (client filter or `q` if added)

**Table columns:**

| Column | Notes |
|--------|-------|
| Date/time | `start_time` local TZ Europe/London |
| Learner | Name |
| Instructor | Name |
| Vehicle | Registration |
| Duration | mm:ss |
| Status | Badge |
| Overall score | “—” if not complete |
| Actions | “View” → detail drawer |

**Session detail drawer:**

- Metadata summary
- Media file statuses (no download URL in MVP — metadata only)
- Processing error code if failed
- Link to AI events for session (filtered)

**Acceptance:**

- [ ] Pagination works with server totals
- [ ] School admin never sees other schools’ sessions

---

### Screen 3 — Failed uploads (`/uploads/failed`)

| Field | Value |
|-------|-------|
| **API** | `GET /admin/failed-uploads` |
| **Roles** | school_admin, verve_admin |

**Purpose:** Ops visibility for stuck pilot sessions.

**Table columns:**

| Column | Notes |
|--------|-------|
| Session ID | Copyable short id |
| Learner | |
| Instructor | |
| File type | road / cabin / telemetry |
| Failed at | timestamp |
| Byte size | |
| Retry count | From `media_files` metadata or session notes |
| Actions | “View session” |

**Banner:** “Instructors should retry from the app. If failures persist, check S3 CORS and presigned expiry.”

**Acceptance:**

- [ ] List refreshes every 60s optional toggle

---

### Screen 4 — Processing queue (`/processing`)

| Field | Value |
|-------|-------|
| **API** | `GET /admin/processing-queue`, `GET /admin/metrics` |
| **Roles** | school_admin, verve_admin |

**UI sections:**

1. **Summary bar:** queue depth, oldest wait (minutes), avg processing time
2. **Active jobs table:** session id, learner, status (`queued`/`running`), started at, wait time
3. **Recently failed (24h):** session id, `processing_error`, link to session

**Verve admin only action (optional MVP):**

- Button “Requeue session” → `POST /admin/sessions/{id}/requeue` (implement if time; else manual SQL runbook)

**Acceptance:**

- [ ] Oldest job highlighted if wait &gt; 30 min

---

### Screen 5 — Instructor engagement (`/engagement`)

| Field | Value |
|-------|-------|
| **API** | `GET /admin/metrics` + `GET /admin/sessions` (aggregate) |
| **Roles** | school_admin, verve_admin |

**Purpose:** Prove instructor adoption during pilot.

**UI elements:**

- Table: instructor name, sessions count (period), last session date, avg overall score
- Sort by sessions desc default
- Highlight instructors with 0 sessions in last 14 days

**Chart:** horizontal bar — sessions per instructor

**Acceptance:**

- [ ] Respects global date range filter

---

### Screen 6 — AI event validation (`/ai-events`)

| Field | Value |
|-------|-------|
| **API** | `GET /admin/ai-events`, `POST /admin/ai-events/{id}/validate` |
| **Roles** | Read: school_admin; Write: verve_admin only |

**Purpose:** Measure and reduce false positives before trusting coaching copy.

**Filters:**

- Event type
- Validation status: unvalidated / confirmed / false_positive / uncertain
- Severity

**Table columns:**

| Column | Notes |
|--------|-------|
| Session date | |
| Learner | |
| Event type | |
| Severity | |
| Time offset | mm:ss |
| Confidence | Show % to admin only |
| Validation | Badge or “Unvalidated” |

**Detail panel (slide-over):**

- Evidence JSON formatted (collapsible)
- Video link: presigned GET URL (verve_admin only, short expiry) — **Phase 2**; MVP show evidence numbers only
- Verdict buttons: Confirm / False positive / Uncertain
- Notes field

**Acceptance:**

- [ ] school_admin sees read-only verdict controls
- [ ] Validation POST updates list without full reload

---

### Screen 7 — Export pilot metrics (`/export`)

| Field | Value |
|-------|-------|
| **API** | `GET /admin/export/metrics?from=&to=&format=csv` |
| **Roles** | school_admin, verve_admin |

**UI elements:**

- Date range selector (inherits global)
- Checkbox options (MVP: fixed bundle):
  - Daily session counts
  - Completion and failure rates
  - Average scores
  - Instructor activity
- Primary: “Download CSV”
- Preview table (first 5 rows) optional

**CSV filename:** `verve-pilot-metrics_{school}_{from}_{to}.csv`

**Acceptance:**

- [ ] File downloads without leaving page
- [ ] Handles empty period gracefully

---

## 4. Login page (`/login`)

- Email + password
- Redirect to `/` on success
- Show error for non-admin roles attempting school portal: “This account does not have admin access.” (instructors use mobile app)

---

## 5. Route and file map

```
apps/admin/
├── app/
│   ├── login/page.tsx
│   ├── layout.tsx              # Sidebar shell
│   ├── page.tsx                # Overview
│   ├── sessions/page.tsx
│   ├── uploads/failed/page.tsx
│   ├── processing/page.tsx
│   ├── engagement/page.tsx
│   ├── ai-events/page.tsx
│   ├── export/page.tsx
│   └── api/auth/login/route.ts
├── components/
│   ├── layout/Sidebar.tsx
│   ├── tables/SessionsTable.tsx
│   └── charts/SessionsPerDay.tsx
├── lib/
│   ├── api.ts                  # fetch wrapper with auth
│   └── auth.ts
└── middleware.ts               # Protect routes
```

---

## 6. Screen-to-API matrix

| Screen | Endpoints |
|--------|-----------|
| Overview | `GET /admin/metrics` |
| Sessions | `GET /admin/sessions` |
| Failed uploads | `GET /admin/failed-uploads` |
| Processing queue | `GET /admin/processing-queue`, `GET /admin/metrics` |
| Engagement | `GET /admin/metrics`, `GET /admin/sessions` |
| AI validation | `GET /admin/ai-events`, `POST /admin/ai-events/{id}/validate` |
| Export | `GET /admin/export/metrics` |

---

## 7. Security and audit

- All pages server-render initial data where possible; secrets never in client bundle.
- Log `admin.view_session` and `admin.export_metrics` to `audit_logs`.
- Presigned video playback only for `verve_admin`; document in pilot DPA.

---

## 8. Responsive behaviour

| Breakpoint | Layout |
|------------|--------|
| Desktop ≥1024px | Sidebar + full tables |
| Tablet | Collapsed sidebar icons |
| Mobile | Not primary target; tables scroll horizontally |

---

## 9. Pilot acceptance (admin)

- [ ] School admin sees only their school data
- [ ] Failed upload from test session appears within 1 minute
- [ ] Export CSV opens in Excel/Numbers correctly
- [ ] Verve admin can mark one event false positive and see it filtered
