# Verve MVP Cursor Rules

You are building Verve, an AI-driven driver training and behavioural analytics platform.

The MVP must be customer-ready for a controlled driving-school pilot.

Core product:

- Android-first instructor app

- Driving-school pilot system

- Learner profiles

- Consent flow

- Session start/end

- Video and telemetry upload

- Backend processing

- AI-assisted post-session feedback

- Admin dashboard

Build principles:

- Production-style code, not toy examples

- British English for user-facing copy

- Simple instructor-first UX

- GDPR-aware consent and retention structure

- Modular architecture

- No unnecessary complexity

- No fake claims about AI accuracy

- Prioritise a working pilot system over advanced features

Preferred stack:

- Mobile: React Native with Expo and TypeScript

- Backend: Python FastAPI

- Database: PostgreSQL

- Storage: AWS S3-compatible structure

- AI worker: Python, OpenCV, MediaPipe, YOLO/Ultralytics later

- Admin dashboard: Next.js or React

- DevOps: GitHub, Docker, GitHub Actions later

MVP scope:

- Instructor login

- Learner management

- Learner consent status

- Start/end driving session

- Upload status

- Session processing status

- Feedback report

- Admin pilot dashboard

- Mock AI first, real telemetry/vision later

Out of scope:

- Real-time in-car feedback

- Public consumer launch

- Insurance API

- iOS app

- Gamification

- Custom dashcam hardware

- OBD integration

When generating code:

- Explain file paths clearly

- Create complete files, not fragments

- Use clean naming

- Add comments only where useful

- Include setup commands

- Include test commands

- Include acceptance criteria

- Avoid overengineering

