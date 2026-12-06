"""Opt-in Gemini Live connectivity check; never runs in the default suite."""

import os
import asyncio

import pytest

from app.core.config import Settings
from app.services.gemini_live_audio import GeminiLiveAudioService


pytestmark = pytest.mark.integration


def test_real_gemini_live_session_can_open() -> None:
    if os.getenv("RUN_GEMINI_LIVE_INTEGRATION") != "1":
        pytest.skip("Set RUN_GEMINI_LIVE_INTEGRATION=1 to use the real Live API.")
    settings = Settings()
    if settings.use_mock_services:
        pytest.skip("Set USE_MOCK_SERVICES=false to enable the real Live integration test.")
    api_key = settings.gemini_api_key.strip() if settings.gemini_api_key else ""
    if not api_key or api_key.lower().startswith(("your_", "replace_", "changeme")):
        pytest.skip("Set GEMINI_API_KEY in the backend environment first.")

    service = GeminiLiveAudioService(
        api_key=api_key,
        model_name=settings.gemini_live_model,
        timeout_seconds=settings.gemini_live_timeout_seconds,
    )
    async def check() -> None:
        async with service.session("integration-check") as session:
            # A short PCM frame proves the native audio input path is accepted;
            # this test intentionally does not assert generated content.
            await session.send_audio(b"\x00\x00" * 320)
            await session.end_audio()

    asyncio.run(check())
