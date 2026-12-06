"""Unit tests for the native Live client boundary without network calls."""

from app.services.gemini_live_audio import GeminiLiveAudioService


def test_live_client_uses_v1beta_api_version() -> None:
    captured: dict[str, object] = {}

    def fake_client(**kwargs: object) -> object:
        captured.update(kwargs)
        return object()

    service = GeminiLiveAudioService(
        api_key="test-key",
        model_name="gemini-3.8-live",
        client_factory=fake_client,
    )

    service._get_client()

    http_options = captured["http_options"]
    assert http_options.api_version == "v1beta"
    assert http_options.timeout == 30_000
