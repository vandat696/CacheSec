"""Classify provider failures without forwarding messages, credentials or account metadata."""

import json


def model_failure_code(status, payload):
    if status != 429:
        return None
    code = "CODEX_RATE_LIMITED"
    try:
        value = json.loads(payload)
        error = value.get("error", {}) if isinstance(value, dict) else {}
        if not isinstance(error, dict):
            return code
        quota_codes = {
            "usage_limit_reached",
            "usage_limit_exceeded",
            "insufficient_quota",
            "quota_exceeded",
            "billing_hard_limit_reached",
        }
        if error.get("type") in quota_codes or error.get("code") in quota_codes:
            return "CODEX_QUOTA_EXCEEDED"
    except (ValueError, TypeError, UnicodeError):
        pass
    return code


def model_error_payload(code):
    if code == "CODEX_QUOTA_EXCEEDED":
        error = {
            "type": "usage_limit_reached",
            "code": "usage_limit_reached",
            "message": "Codex usage limit reached.",
        }
    elif code == "CODEX_RATE_LIMITED":
        error = {
            "type": "rate_limit_error",
            "code": "rate_limit_exceeded",
            "message": "Codex request rate limited.",
        }
    else:
        error = {"message": "Model request failed"}
    return json.dumps({"error": error}).encode("utf-8")
