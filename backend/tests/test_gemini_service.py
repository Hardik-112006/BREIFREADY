"""Tests for the Gemini model fallback. No network calls."""

import pytest
from pydantic import BaseModel

from app.services.gemini_service import GeminiError, GeminiService


class Reply(BaseModel):
    word: str


class ApiError(Exception):
    def __init__(self, code):
        super().__init__("api error")
        self.code = code


def service(monkeypatch, failures: dict) -> tuple:
    gemini, calls = GeminiService(api_key="test-key", model="main"), []
    gemini.fallback_model = "backup"

    def request(model, prompt, schema):
        calls.append(model)
        if model in failures:
            raise failures[model]
        return '{"word": "ok"}'

    monkeypatch.setattr(gemini, "_request", request)
    monkeypatch.setattr("app.services.gemini_service.RETRY_PAUSE_SECONDS", 0)
    return gemini, calls


@pytest.mark.parametrize("error", [ApiError(503), ApiError(429), TimeoutError()])
def test_busy_model_switches_to_backup_and_stays_there(monkeypatch, error):
    gemini, calls = service(monkeypatch, {"main": error})
    assert gemini.generate_json("p", Reply).word == "ok"
    assert gemini.generate_json("p", Reply).word == "ok"
    assert calls == ["main", "backup", "backup"]


def test_bad_key_is_not_retried(monkeypatch):
    gemini, calls = service(monkeypatch, {"main": ApiError(403)})
    with pytest.raises(GeminiError, match="403"):
        gemini.generate_json("p", Reply)
    assert calls == ["main"]


def test_both_models_failing_raises_gemini_error(monkeypatch):
    gemini, calls = service(monkeypatch, {"main": ApiError(503), "backup": ApiError(503)})
    with pytest.raises(GeminiError, match="503"):
        gemini.generate_json("p", Reply)
    assert calls == ["main", "backup", "backup"]


def test_brief_backup_outage_is_retried_once(monkeypatch):
    failures = {"main": ApiError(503), "backup": ApiError(503)}
    gemini, calls = service(monkeypatch, failures)
    request = gemini._request

    def recover_after_first_backup_call(model, prompt, schema):
        if calls.count("backup") == 1:
            failures.pop("backup", None)
        return request(model, prompt, schema)

    monkeypatch.setattr(gemini, "_request", recover_after_first_backup_call)
    assert gemini.generate_json("p", Reply).word == "ok"
    assert calls == ["main", "backup", "backup"]
