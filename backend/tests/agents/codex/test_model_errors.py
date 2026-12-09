import json

import pytest

from app.agents.codex.model_errors import model_error_payload, model_failure_code


@pytest.mark.parametrize(
    "error",
    [
        {"type": "usage_limit_reached"},
        {"code": "insufficient_quota"},
        {"code": "quota_exceeded"},
        {"type": "usage_limit_exceeded"},
    ],
)
def test_quota_is_classified_only_from_structured_provider_codes(error):
    raw = json.dumps({"error": {**error, "message": "PRIVATE", "resets_at": 123}}).encode()
    assert model_failure_code(429, raw) == "CODEX_QUOTA_EXCEEDED"
    safe = model_error_payload("CODEX_QUOTA_EXCEEDED")
    assert "PRIVATE" not in safe.decode()
    assert "resets_at" not in safe.decode()
    assert json.loads(safe)["error"]["type"] == "usage_limit_reached"


@pytest.mark.parametrize(
    "payload",
    [
        b"not-json",
        b'{"error":{"message":"quota exhausted PRIVATE"}}',
        b'{"error":{"code":"rate_limit_exceeded"}}',
        b'{"error":[]}',
        b'{"error":{"code":{"untrusted":"PRIVATE"}}}',
    ],
)
def test_bare_or_unknown_429_is_not_mislabeled_as_exhausted_weekly_quota(payload):
    assert model_failure_code(429, payload) == "CODEX_RATE_LIMITED"
    assert model_failure_code(503, payload) is None
    assert "PRIVATE" not in model_error_payload("CODEX_RATE_LIMITED").decode()
