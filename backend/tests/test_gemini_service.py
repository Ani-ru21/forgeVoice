"""Unit tests for Gemini text generation without making network requests."""

import asyncio

import pytest
from google.genai import errors as genai_errors

from app.core.exceptions import GeminiServiceError
from app.services.gemini_live import GeminiTextService


class FakeResponse:
    def __init__(self, text: str | None) -> None:
        self.text = text


class FakeModels:
    def __init__(self, response: FakeResponse | None = None, error: Exception | None = None) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, object]] = []

    async def generate_content(self, **kwargs: object) -> FakeResponse:
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        assert self.response is not None
        return self.response


class FakeAsyncClient:
    def __init__(self, models: FakeModels) -> None:
        self.models = models


class FakeClient:
    def __init__(self, models: FakeModels) -> None:
        self.aio = FakeAsyncClient(models)


def test_gemini_text_service_returns_mocked_response() -> None:
    models = FakeModels(response=FakeResponse("A real-looking mocked answer."))
    service = GeminiTextService(
        api_key="test-key",
        model_name="gemini-test-model",
        client_factory=lambda **_: FakeClient(models),
    )

    result = asyncio.run(service.generate_reply("session-1", "Explain the test", "en-hi"))

    assert result == "A real-looking mocked answer."
    assert models.calls[0]["model"] == "gemini-test-model"
    assert "en-hi" in str(models.calls[0]["contents"])


@pytest.mark.parametrize("api_key", [None, "your_gemini_api_key_here"])
def test_missing_api_key_is_reported_without_creating_client(
    api_key: str | None,
) -> None:
    created = False

    def fail_if_created(**_: object) -> FakeClient:
        nonlocal created
        created = True
        raise AssertionError("client must not be created without an API key")

    service = GeminiTextService(
        api_key=api_key,
        model_name="gemini-test-model",
        client_factory=fail_if_created,
    )

    with pytest.raises(GeminiServiceError) as exc_info:
        asyncio.run(service.generate_reply("session-1", "Explain the test"))

    assert exc_info.value.code == "gemini_not_configured"
    assert created is False


@pytest.mark.parametrize(
    ("status_code", "expected_code", "expected_status"),
    [
        (401, "gemini_authentication_error", 502),
        (429, "gemini_rate_limited", 429),
    ],
)
def test_gemini_api_errors_are_safe_and_structured(
    status_code: int, expected_code: str, expected_status: int
) -> None:
    models = FakeModels(
        error=genai_errors.ClientError(
            status_code,
            {"error": {"message": "private provider details"}},
        )
    )
    service = GeminiTextService(
        api_key="test-key",
        model_name="gemini-test-model",
        client_factory=lambda **_: FakeClient(models),
    )

    with pytest.raises(GeminiServiceError) as exc_info:
        asyncio.run(service.generate_reply("session-1", "Explain the test"))

    assert exc_info.value.code == expected_code
    assert exc_info.value.status_code == expected_status
    assert "private provider details" not in str(exc_info.value)


def test_gemini_timeout_is_reported_as_gateway_timeout() -> None:
    models = FakeModels(error=TimeoutError())
    service = GeminiTextService(
        api_key="test-key",
        model_name="gemini-test-model",
        client_factory=lambda **_: FakeClient(models),
    )

    with pytest.raises(GeminiServiceError) as exc_info:
        asyncio.run(service.generate_reply("session-1", "Explain the test"))

    assert exc_info.value.code == "gemini_timeout"
    assert exc_info.value.status_code == 504
