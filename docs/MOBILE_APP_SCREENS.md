# Verve MVP — Mobile App Screens (Instructor)

**Platform:** React Native (Expo) · TypeScript · Android-first  
**Audience:** Driving instructor  
**Copy:** British English · Constructive tone · No technical AI jargon

---

## 1. Navigation structure

```mermaid
flowchart TD
    Auth[Auth Stack]
    Main[Main Tabs]
    Session[Session Stack]

    Auth --> Login
    Login --> Main
    Main --> Home[Home / Learners]
    Main --> History[History]
    Main --> Settings[Settings]

    Home --> SelectLearner
    SelectLearner --> Consent
    Consent --> StartSession
    StartSession --> Recording
    Recording --> EndUpload[End + Upload Stack]
    EndUpload --> Processing
    Processing --> Report
    Report --> Notes
    History --> Report
```

**Stacks:**

| Stack | Screens |
|-------|---------|
| `AuthStack` | Login |
| `MainTabs` | Learners (home), History, Settings |
| `SessionStack` | Consent, Start, Recording, Upload, Processing, Report, Notes |

**Deep linking (pilot):** `verve://session/{id}/report` — optional Phase 2.

---

## 2. Design tokens

| Token | Value | Usage |
|-------|-------|-------|
| `colour.primary` | `#1E3A5F` | Headers, primary buttons |
| `colour.success` | `#2E7D32` | Score green (≥75) |
| `colour.warning` | `#F9A825` | Score amber (50–74) |
| `colour.danger` | `#C62828` | Score red (&lt;50) |
| `colour.background` | `#F5F7FA` | Screen background |
| `colour.surface` | `#FFFFFF` | Cards |
| `spacing.md` | 16 | Standard padding |
| `typography.title` | 22/sp semibold | Screen titles |
| `typography.body` | 16/sp regular | Body text |
| `minTouch` | 48dp | Buttons |

Use existing component library pattern: `src/components/ui/*`, `src/theme/*`.

---

## 3. Screen specifications

### Screen 1 — Login

| Field | Value |
|-------|-------|
| **Route** | `Auth/Login` |
| **API** | `POST /auth/login` |
| **Entry** | App launch (no token) |

**UI elements:**

- Logo + tagline: “Post-lesson coaching, made simple.”
- Email field (keyboard: email)
- Password field (secure)
- Primary button: “Sign in”
- Link: “Contact support” → mailto / support URL

**States:**

| State | Behaviour |
|-------|-----------|
| Loading | Disable form, spinner on button |
| Error | Inline banner: “Email or password incorrect.” |
| Success | Store JWT in `expo-secure-store`, navigate to Main |

**Acceptance:**

- [ ] Token persists across app restart until expiry
- [ ] 401 shows friendly message, not stack trace

---

### Screen 2 — Select learner (Home)

| Field | Value |
|-------|-------|
| **Route** | `Main/Learners` |
| **API** | `GET /learners` |

**UI elements:**

- Header: “Your learners” + add button (+)
- Search bar (filters local list)
- List row: name, consent badge, last session date
- Empty state: “No learners yet. Add your first learner.”

**Consent badge:**

| Status | Colour | Label |
|--------|--------|-------|
| `granted` | Green | Consent given |
| `pending` | Amber | Consent needed |
| `revoked` | Red | Consent withdrawn |

**Actions:**

- Tap row → Consent screen (if not granted) OR Start session (if granted)
- Add → modal: full name → `POST /learners`

**Acceptance:**

- [ ] Pull-to-refresh reloads list
- [ ] Only school learners visible

---

### Screen 3 — Learner consent

| Field | Value |
|-------|-------|
| **Route** | `Session/Consent` |
| **API** | `GET /learners/{id}`, `POST /learners/{id}/consent` |

**UI elements:**

- Learner name header
- Plain-language explanation (3 short bullets):
  - What is recorded (dashcam + phone movement data)
  - Who can see it (instructor, school, Verve for processing)
  - How long it is kept (e.g. 30 days for video)
- Checkbox: “I confirm this learner has agreed to recording for coaching purposes.”
- Primary: “Record consent” → `POST consent granted, method=in_app`
- Secondary: “Log paper consent” → same API with `method=paper_logged` + optional ref notes

**Blocked state (`revoked`):**

- Message: “This learner has withdrawn consent. You cannot start a new session.”
- No start button

**Acceptance:**

- [ ] Cannot navigate to Start without `granted`
- [ ] Consent API called once per action

---

### Screen 4 — Start session

| Field | Value |
|-------|-------|
| **Route** | `Session/Start` |
| **API** | `GET /vehicles`, `POST /sessions` |

**UI elements:**

- Selected learner card
- Vehicle picker (dropdown of active vehicles)
- Pre-flight checklist (static):
  - Dashcam recording started
  - Phone positioned securely
  - Do not use phone while driving
- Primary: “Start lesson”

**On start:**

1. Request location + motion permissions if not granted
2. `POST /sessions` → receive `session_id`
3. Start telemetry sampler (background task)
4. Navigate to Recording

**Acceptance:**

- [ ] `409 CONSENT_REQUIRED` returns user to Consent screen

---

### Screen 5 — Recording active

| Field | Value |
|-------|-------|
| **Route** | `Session/Recording` |
| **API** | None (local only) |

**UI elements:**

- Large status: “Lesson in progress”
- Elapsed timer (mm:ss)
- Subtle indicator: “Recording movement data” (no scary red dot required for telemetry-only)
- Reminder text: “Keep your attention on the road. Only interact when parked.”
- Primary (enabled when parked — honour system for MVP): “End lesson”

**Local behaviour:**

- Append telemetry to local JSON file every 1s (configurable)
- Store `session_id`, `start_time` in AsyncStorage for crash recovery

**Acceptance:**

- [ ] Timer accurate after backgrounding
- [ ] Crash recovery offers “Resume lesson” or “Discard”

---

### Screen 6 — End session

| Field | Value |
|-------|-------|
| **Route** | `Session/End` (modal or step after Recording) |
| **API** | `PATCH /sessions/{id}/end` |

**UI elements:**

- Confirm: “End this lesson?”
- Optional: lesson duration display
- Primary: “End and upload”
- On confirm: stop telemetry, call end API, navigate to Upload

**Acceptance:**

- [ ] `end_time` sent to server
- [ ] Status becomes `uploading`

---

### Screen 7 — Attach media + upload progress

| Field | Value |
|-------|-------|
| **Route** | `Session/Upload` |
| **API** | `upload-init`, S3 PUT, `upload-complete` |

**Step A — Attach files (if not already captured in-app):**

- “Road-facing video” — pick file button
- “Cabin-facing video” — pick file button
- Telemetry: auto-attached (read-only row with size)

**Step B — Upload:**

- Overall progress bar (0–100%)
- Per-file rows: icon, name, status (`Waiting`, `Uploading`, `Complete`, `Failed`)
- Primary: “Upload now” (disabled until required files selected)
- Secondary on failure: “Retry failed files”

**Copy:**

- “Use Wi‑Fi when possible. Large videos may take several minutes.”

**Implementation notes:**

- Use `fetch` PUT to presigned URL with progress via `XMLHttpRequest` or `expo-file-system` uploadAsync
- Parallel uploads max 2 at a time to avoid radio contention

**Acceptance:**

- [ ] Retry only failed files
- [ ] Navigate to Processing when `upload-complete` succeeds

---

### Screen 8 — Processing status

| Field | Value |
|-------|-------|
| **Route** | `Session/Processing` |
| **API** | Poll `GET /sessions/{id}` every 10s; `GET /sessions/{id}/summary` |

**UI elements:**

- Illustration + “Preparing your lesson report”
- Subtext: “This usually takes about 10 minutes.”
- Status steps (visual stepper):
  1. Upload complete ✓
  2. Analysing lesson (spinner)
  3. Report ready
- Secondary: “Back to learners” (polling continues in background — optional MVP: in-app only)

**Transitions:**

| Server status | Action |
|---------------|--------|
| `processing` | Stay |
| `complete` | Auto-navigate to Report |
| `failed` | Show error + “Contact support” with session id |

**Acceptance:**

- [ ] Polling stops on unmount
- [ ] Failed state shows non-technical message

---

### Screen 9 — Session feedback report

| Field | Value |
|-------|-------|
| **Route** | `Session/Report` |
| **API** | `GET /sessions/{id}/summary` |

**UI elements:**

1. **Header:** Learner name, lesson date, duration
2. **Overall score** — large number + traffic-light colour
3. **Sub-scores** (3 cards): Focus, Smoothness, Following distance
4. **Top coaching points** — numbered list, max 3 (from API)
5. **Events section** — collapsible “What we noticed” (max 10 shown, “+ N more” if needed)
   - Row: plain label (map `event_type` → copy), severity chip, timestamp `mm:ss`
6. **Disclaimer** footer (small)
7. Primary: “Add instructor notes”
8. Secondary: “Done” → Home

**Event label mapping (user-facing):**

| `event_type` | Label |
|--------------|-------|
| `distraction` | Eyes off road |
| `harsh_braking` | Sharp braking |
| `harsh_acceleration` | Quick acceleration |
| `tailgating` | Following too closely |
| `no_head_check` | Mirror/head check (beta) |

**Acceptance:**

- [ ] Never show confidence % to instructor
- [ ] Exactly 3 coaching points displayed
- [ ] Experimental events show “(beta)” label

---

### Screen 10 — Instructor notes

| Field | Value |
|-------|-------|
| **Route** | `Session/Notes` |
| **API** | `PUT /sessions/{id}/notes` |

**UI elements:**

- Multiline text input (max 2000)
- Character counter
- Primary: “Save notes”
- Auto-load existing notes if present

**Acceptance:**

- [ ] Save success toast
- [ ] Notes visible when reopening report from History

---

### Screen 11 — Learner history

| Field | Value |
|-------|-------|
| **Route** | `Main/History` or `Learner/History` |
| **API** | `GET /sessions?learner_id=` |

**UI elements:**

- Filter by learner (dropdown)
- List: date, duration, overall score chip, status
- Tap → Report (if complete) or Processing/Upload (if in progress)

**Acceptance:**

- [ ] Sorted by date descending

---

### Screen 12 — Settings / support

| Field | Value |
|-------|-------|
| **Route** | `Main/Settings` |
| **API** | `GET /me` |

**UI elements:**

- Account: name, email, school name
- Toggle: “Upload on Wi‑Fi only” (local preference)
- Link: Privacy notice (static URL or in-app WebView)
- Link: Support email
- Button: “Sign out” (clear SecureStore)

**Acceptance:**

- [ ] Sign out requires re-login

---

## 4. App state (Zustand or Context)

```typescript
interface SessionStore {
  activeSessionId: string | null;
  phase: 'idle' | 'recording' | 'uploading' | 'processing';
  telemetryFileUri: string | null;
  localFiles: {
    road_video?: string;
    cabin_video?: string;
  };
}
```

---

## 5. Permissions (Android)

| Permission | When requested |
|------------|----------------|
| `ACCESS_FINE_LOCATION` | Before first session start |
| `ACTIVITY_RECOGNITION` / accelerometer | Before recording |
| `READ_MEDIA_VIDEO` | On file pick |
| Notifications (optional) | When report ready if backgrounded |

---

## 6. Error and offline UX

| Scenario | UX |
|----------|-----|
| No network on login | “Check your connection and try again.” |
| Token expired | Redirect to Login with toast |
| Upload failed mid-way | Per-file retry, preserve completed |
| Processing failed | “We couldn’t prepare this report. Your upload is saved — our team will follow up.” + session id |

---

## 7. File map (implementation)

```
apps/mobile/
├── app/                    # Expo Router routes
│   ├── (auth)/login.tsx
│   ├── (tabs)/learners.tsx
│   ├── (tabs)/history.tsx
│   ├── (tabs)/settings.tsx
│   └── session/
│       ├── consent.tsx
│       ├── start.tsx
│       ├── recording.tsx
│       ├── upload.tsx
│       ├── processing.tsx
│       ├── report.tsx
│       └── notes.tsx
├── src/
│   ├── api/client.ts
│   ├── hooks/useSessionPolling.ts
│   ├── services/telemetryRecorder.ts
│   ├── services/uploadService.ts
│   └── components/
│       ├── ScoreCard.tsx
│       ├── CoachingPoints.tsx
│       └── EventList.tsx
```

---

## 8. Screen-to-API matrix

| Screen | Endpoints |
|--------|-----------|
| Login | `POST /auth/login` |
| Learners | `GET /learners`, `POST /learners` |
| Consent | `GET /learners/{id}`, `POST /learners/{id}/consent` |
| Start | `GET /vehicles`, `POST /sessions` |
| End | `PATCH /sessions/{id}/end` |
| Upload | `POST upload-init`, S3 PUT, `PATCH upload-complete` |
| Processing | `GET /sessions/{id}`, `GET /summary` |
| Report | `GET /summary` |
| Notes | `PUT /sessions/{id}/notes` |
| History | `GET /sessions` |

---

## 9. Pilot demo script (5 minutes)

1. Sign in as demo instructor.
2. Select learner “Alex Taylor” (consent granted).
3. Start session → record 30s (or skip with test flag).
4. End → attach two small test MP4s + telemetry.
5. Upload → show progress.
6. (Pre-seeded fast session) Open report with scores and 3 points.
7. Add note → save → show in history.

Test flag: `EXPO_PUBLIC_MOCK_SESSION=true` loads fixture summary without worker.
