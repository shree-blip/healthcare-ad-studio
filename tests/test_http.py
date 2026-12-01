import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from studio.http_app import dispatch


TOKEN = "team-password-for-tests"


def _body(payload):
    return json.dumps(payload).encode("utf-8")


def test_refuses_to_start_without_a_password(monkeypatch):
    monkeypatch.delenv("STUDIO_ACCESS_TOKEN", raising=False)
    status, _, raw = dispatch("GET", "/", {}, b"", token="")
    assert status == 503
    assert b"STUDIO_ACCESS_TOKEN" in raw


def test_login_and_clinic_list_hide_secrets(monkeypatch):
    monkeypatch.setenv("STUDIO_ACCESS_TOKEN", TOKEN)
    status, headers, raw = dispatch("POST", "/api/login", {}, _body({"password": "nope"}), token=TOKEN)
    assert status == 401
    status, headers, raw = dispatch("POST", "/api/login", {}, _body({"password": TOKEN}), token=TOKEN)
    assert status == 200
    cookie = headers["Set-Cookie"]
    assert TOKEN not in cookie
    session = cookie.split(";", 1)[0]
    status, _, raw = dispatch("GET", "/api/clinics", {"Cookie": session}, b"", token=TOKEN)
    assert status == 200
    payload = json.loads(raw)
    ids = [clinic["id"] for clinic in payload["clinics"]]
    assert ids == ["ihwc", "naperville"]
    blob = raw.decode("utf-8")
    assert "VOICE_ID" not in blob
    assert "IHWC_PROVIDER" not in blob
    naperville = next(clinic for clinic in payload["clinics"] if clinic["id"] == "naperville")
    assert naperville["legitscript_certified"] is True
    assert naperville["certification_scope"] == "unverified"


def test_preflight_blocks_a_render_without_footage_and_voice(monkeypatch):
    monkeypatch.setenv("STUDIO_ACCESS_TOKEN", TOKEN)
    _, headers, _ = dispatch("POST", "/api/login", {}, _body({"password": TOKEN}), token=TOKEN)
    session = headers["Set-Cookie"].split(";", 1)[0]
    status, _, raw = dispatch(
        "POST",
        "/api/preflight",
        {"Cookie": session},
        _body({"entity_id": "ihwc", "script": "Book your free consultation."}),
        token=TOKEN,
    )
    assert status == 200
    payload = json.loads(raw)
    assert payload["pass"] is False
    ids = [item["id"] for item in payload["compliance"]["failures"]]
    assert "footage_missing" in ids
    assert "voice_missing" in ids
