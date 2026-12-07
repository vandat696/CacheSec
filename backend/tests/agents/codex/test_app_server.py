import json

import pytest

from app.agents.codex import app_server


@pytest.mark.parametrize(
    "login, expected",
    [
        ({"auth_mode": "chatgpt", "tokens": {"access_token": "fixture"}}, True),
        ({"auth_mode": "apikey", "OPENAI_API_KEY": "fixture", "tokens": {"old": "fixture"}}, False),
        ({"OPENAI_API_KEY": "fixture"}, False),
        ({"tokens": {"access_token": "fixture"}}, True),
    ],
)
def test_login_routing_respects_explicit_auth_mode(monkeypatch, tmp_path, login, expected):
    path = tmp_path / "auth.json"
    path.write_text(json.dumps(login), encoding="utf-8")
    monkeypatch.setattr(app_server, "login_path", lambda: path)
    assert app_server.uses_chatgpt_login() is expected


@pytest.mark.parametrize(
    "login",
    [
        {"auth_mode": "external", "tokens": {"access_token": "fixture"}},
        {"OPENAI_API_KEY": "fixture", "tokens": {"access_token": "fixture"}},
        {},
    ],
)
def test_unknown_or_ambiguous_login_never_guesses_a_credential_destination(
    monkeypatch, tmp_path, login
):
    path = tmp_path / "auth.json"
    path.write_text(json.dumps(login), encoding="utf-8")
    monkeypatch.setattr(app_server, "login_path", lambda: path)
    with pytest.raises(RuntimeError, match="CODEX_LOGIN_"):
        app_server.uses_chatgpt_login()
