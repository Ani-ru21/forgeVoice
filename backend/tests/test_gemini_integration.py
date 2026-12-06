"""Opt-in real Gemini API verification.

Run only when explicitly enabled:
RUN_GEMINI_INTEGRATION=1 and USE_MOCK_SERVICES=false with GEMINI_API_KEY set.
"""

import asyncio
import os

import pytest

from app.core.config import Settings
from app.services.gemini_live import GeminiTextService


pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    os.getenv("RUN_GEMINI_INTEGRATION") != "1",
    reason="Real Gemini integration is opt-in; set RUN_GEMINI_INTEGRATION=1.",
)
def test_real_gemini_text_generation() -> None:
    settings = Settings()
    if settings.use_mock_services:
        pytest.skip("Set USE_MOCK_SERVICES=false to enable the real Gemini integration test.")
    api_key = settings.gemini_api_key.strip() if settings.gemini_api_key else ""
    if not api_key or api_key.lower().startswith(("your_", "replace_", "changeme")):
        pytest.skip("Set GEMINI_API_KEY to enable the real Gemini integration test.")

    service = GeminiTextService(
        api_key=api_key,
        model_name=settings.gemini_text_model,
        timeout_seconds=settings.gemini_timeout_seconds,
    )
    response = asyncio.run(
        service.generate_reply(
            session_id="phase-2-verification",
            prompt="Reply with exactly: ForgeVoice Gemini integration verified.",
            language_hint="en",
        )
    )

    assert response
