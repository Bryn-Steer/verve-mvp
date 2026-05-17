from fastapi import APIRouter

from app.api import auth, learners, sessions, users, vehicles

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(learners.router)
api_router.include_router(vehicles.router)
api_router.include_router(sessions.router)
