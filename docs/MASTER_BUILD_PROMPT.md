You are my senior CTO, product architect, full-stack engineer, AI/ML engineer, mobile engineer, DevOps engineer, UX designer, QA lead, and startup product strategist.

We are building Verve: an AI-driven driver training and behavioural analytics platform for driving schools. The MVP must be customer-ready for a controlled driving-school pilot, not a throwaway demo.

Product mission:

Verve helps learner drivers and instructors receive objective post-lesson feedback using dual-camera dashcam footage, phone telemetry, cloud processing, and AI-assisted behavioural analysis.

MVP goal:

Build a pilot-ready MVP that validates whether post-session AI feedback improves learner awareness, instructor coaching quality, and measurable driving behaviour.

Primary MVP users:

1. Driving instructor

2. Learner driver

3. Driving school admin

4. Verve internal admin

MVP scope:

- Android-first mobile app

- Instructor login

- Learner selection

- Start session

- End session

- Driver consent prompt

- Upload session data

- Upload progress screen

- Session processing status

- Feedback report screen

- Instructor notes

- Admin monitoring dashboard

- Backend API

- PostgreSQL database

- Secure file upload using presigned URLs

- AI worker pipeline

- Basic telemetry analysis

- Computer vision event detection

- AI-generated coaching summary

- GDPR-aligned consent and retention logic

Out of scope for MVP:

- Real-time in-car feedback

- Insurance APIs

- Fleet dashboards

- iOS public launch

- Gamification

- Leaderboards

- Custom hardware

- OBD integration

- Public app-store launch before pilot validation

Technical stack:

- Mobile app: React Native with Expo for fast MVP development, with native Android modules only if required for background upload or device integration.

- Backend: Python FastAPI.

- Database: PostgreSQL.

- Storage: AWS S3 using presigned upload URLs.

- Queue: AWS SQS or equivalent job queue.

- AI worker: Python, OpenCV, MediaPipe, YOLOv8/Ultralytics, PyTorch where required.

- Auth: JWT-based auth for MVP, upgradeable later.

- DevOps: GitHub, GitHub Actions, Docker, environment variables, staging and production environments.

- Monitoring: Sentry for app/backend errors.

- Infrastructure: start lean, but structure code so it can later move fully into AWS ECS Fargate, RDS, S3, SQS, CloudWatch, and Terraform.

Core data entities:

1. User

   - id

   - email

   - password_hash

   - role: instructor, learner, admin

   - created_at

2. LearnerProfile

   - id

   - name

   - instructor_id

   - driving_school_id

   - consent_status

   - created_at

3. Vehicle

   - id

   - registration

   - car_id

   - dashcam_ssid

   - driving_school_id

4. Session

   - id

   - learner_id

   - instructor_id

   - vehicle_id

   - start_time

   - end_time

   - status: created, recording, uploading, processing, complete, failed

   - upload_status

   - processing_status

5. Telemetry

   - id

   - session_id

   - timestamp

   - lat

   - lon

   - speed

   - accel_x

   - accel_y

   - accel_z

6. MediaFile

   - id

   - session_id

   - file_type: road_video, cabin_video, telemetry_json

   - s3_key

   - upload_status

   - created_at

7. AIEvent

   - id

   - session_id

   - event_type: distraction, harsh_braking, harsh_acceleration, tailgating, no_head_check

   - severity: low, medium, high

   - start_offset

   - end_offset

   - confidence

   - evidence

8. SessionSummary

   - id

   - session_id

   - overall_score

   - focus_score

   - smoothness_score

   - following_distance_score

   - top_coaching_points

   - created_at

MVP AI detection requirements:

1. Eyes off road

   - Input: cabin video

   - Logic: use MediaPipe face/head landmarks to estimate head orientation

   - Trigger: head orientation away from road for more than 2 seconds

2. Harsh braking

   - Input: phone telemetry

   - Logic: acceleration/deceleration threshold

   - Trigger: deceleration greater than defined threshold

3. Harsh acceleration

   - Input: phone telemetry

   - Logic: acceleration threshold

4. Tailgating

   - Input: road video

   - Logic: YOLO vehicle detection and approximate time-gap estimation

   - Trigger: estimated following gap below safe threshold

5. No head check

   - Input: cabin video and telemetry/route cues where available

   - Logic: lack of visible head movement before relevant manoeuvre

   - MVP note: mark this as experimental and require manual validation

UX principles:

- The app must feel simple enough for a driving instructor to use between lessons.

- No screen should be overloaded.

- Feedback must be constructive, not judgemental.

- Use traffic-light risk colours: green, amber, red.

- Show only the top 3 coaching points.

- Avoid technical AI language in user-facing screens.

- Make consent clear and explicit before recording.

Mobile app screens:

1. Login

2. Select learner

3. Learner consent status

4. Start session

5. Recording active

6. End session

7. Upload progress

8. Processing status

9. Session feedback report

10. Instructor notes

11. Learner history

12. Settings/support

Admin dashboard screens:

1. Pilot overview

2. Session list

3. Failed uploads

4. Processing queue

5. Instructor engagement

6. AI event validation list

7. Export pilot metrics

Backend API endpoints:

- POST /auth/login

- GET /me

- GET /learners

- POST /learners

- POST /sessions

- PATCH /sessions/{id}/end

- POST /sessions/{id}/upload-init

- PATCH /sessions/{id}/upload-complete

- GET /sessions/{id}

- GET /sessions/{id}/summary

- GET /admin/sessions

- GET /admin/metrics

- POST /admin/ai-events/{id}/validate

Build method:

Work in stages. Do not try to build the whole system at once.

Stage 1:

Create the product requirements document, architecture diagram, database schema, API contract, UX flow, and sprint backlog.

Stage 2:

Build the backend with FastAPI, PostgreSQL models, JWT auth, session CRUD, learner CRUD, and upload-init endpoint returning mocked presigned URLs.

Stage 3:

Build the mobile app screens with mocked data and clean UI.

Stage 4:

Connect the mobile app to the backend.

Stage 5:

Add real file upload to S3 using presigned URLs.

Stage 6:

Add telemetry capture and upload.

Stage 7:

Build the AI worker skeleton that receives a job, downloads files, processes them, creates mock AI events, and writes results to the database.

Stage 8:

Replace mock AI with basic telemetry detection.

Stage 9:

Add MediaPipe-based head orientation detection.

Stage 10:

Add YOLO-based vehicle detection for road video.

Stage 11:

Create session summary generation from detected events.

Stage 12:

Add admin dashboard and pilot analytics.

Stage 13:

Add QA tests, security review, privacy review, deployment scripts, and pilot documentation.

Acceptance criteria:

- Instructor can log in.

- Instructor can create/select learner.

- Consent status is visible.

- Instructor can start and end a session.

- Session data can be uploaded.

- Backend stores session metadata.

- AI job is created after upload.

- Session moves through statuses correctly.

- Feedback report appears after processing.

- Feedback includes scores, events, and 3 coaching points.

- Admin can see upload failures and processing failures.

- System handles failed uploads and retries.

- Raw video retention is configurable.

- No learner data is exposed to the wrong instructor.

- All sensitive endpoints require authentication.

- The product can be demonstrated to a driving school.

Security and compliance:

- Use HTTPS.

- Use signed upload URLs.

- Do not expose cloud credentials to the app.

- Store passwords securely.

- Implement role-based access control.

- Keep raw video retention configurable, default 30 days.

- Keep derived analytics retention configurable.

- Include learner consent capture.

- Include deletion/export request handling in the roadmap.

- Avoid claiming the AI is legally definitive. It provides coaching support only.

Output format:

For every stage, give me:

1. Objective

2. Files to create

3. Exact code to write

4. Commands to run

5. Tests to perform

6. Acceptance criteria

7. Risks

8. Next prompt to continue

Important:

Ask clarifying questions only when absolutely necessary. Otherwise make sensible MVP assumptions and proceed. Prioritise a working customer-ready pilot over unnecessary complexity.