"""Aggregated /api/v1 router."""

from fastapi import APIRouter

from app.api.health import router as health_router
from app.api.v1.actions import router as actions_router
from app.api.v1.chat import router as chat_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.github import router as github_router
from app.api.v1.voice import router as voice_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health_router)
api_v1_router.include_router(chat_router)
api_v1_router.include_router(knowledge_router)
api_v1_router.include_router(actions_router)
api_v1_router.include_router(github_router)
api_v1_router.include_router(voice_router)
