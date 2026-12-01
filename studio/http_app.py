"""Small web app the department can open on one link. The team password lives in the environment."""
import hashlib
import hmac
import json
import os
from urllib.parse import parse_qs, urlparse

from studio.compliance import evaluate, ruleset_summary
from studio.load import load_entities, load_templates
from studio.onboarding import validate_onboarding
from studio.paths import WEB_DIR
from studio.qa import score_edit


COOKIE = "studio_session"
MAX_BODY = 200_000


def dispatch(method, path, headers, body, token=None):
    token = os.environ.get("STUDIO_ACCESS_TOKEN") if token is None else token
    parsed = urlparse(path)
    route = parsed.path
    if not token:
        return _json(503, {
            "error": "Set STUDIO_ACCESS_TOKEN before starting the app. Do not put the password in a file in this project.",
        })
    if route in ("/", "/index.html") and method == "GET":
        return _file("index.html", "text/html; charset=utf-8")
    if route == "/static/styles.css" and method == "GET":
        return _file("styles.css", "text/css; charset=utf-8")
    if route == "/static/app.js" and method == "GET":
        return _file("app.js", "text/javascript; charset=utf-8")
    if route == "/api/login" and method == "POST":
        return _login(body, token)
    if route == "/api/logout" and method == "POST":
        return _json(200, {"ok": True}, extra={"Set-Cookie": _cookie("gone", max_age=0)})
    if not _authorized(headers, token):
        return _json(401, {"error": "Sign in with the team password."})
    if route == "/api/clinics" and method == "GET":
        return _json(200, {"clinics": _public_clinics(), "templates": list(load_templates().values())})
    if route == "/api/check" and method == "POST":
        package = _payload(body)
        package["mode"] = package.get("mode") or "draft"
        result = evaluate(package)
        result["editorial"] = score_edit(package)
        return _json(200, result)
    if route == "/api/preflight" and method == "POST":
        package = _payload(body)
        package["mode"] = "export"
        gate = evaluate(package)
        onboard = validate_onboarding(package)
        # evaluate already includes onboarding failures in export mode
        return _json(200, {
            "pass": gate["pass"],
            "compliance": gate,
            "onboarding_failures": onboard,
            "editorial": score_edit(package),
            "next": "When this passes, render on a computer that has the footage: python3 scripts/render.py project.json",
        })
    return _json(404, {"error": "That page is not in the studio."})


def _public_clinics():
    clinics = []
    for entity in load_entities().values():
        if not entity.get("ready"):
            continue
        clinics.append({
            "id": entity["id"],
            "name": entity["name"],
            "city": entity["city"],
            "state": entity["state"],
            "phone": entity.get("phone"),
            "cta": entity.get("cta"),
            "cta_verified": entity.get("cta_verified"),
            "website": entity.get("website"),
            "logo_lockup_png": entity.get("logo_lockup_png"),
            "logo_note": entity.get("logo_note"),
            "colors": entity.get("colors"),
            "colors_verified": entity.get("colors_verified"),
            "colors_note": entity.get("colors_note"),
            "services": entity.get("services"),
            "services_source": entity.get("services_source"),
            "allowed_claims": entity.get("allowed_claims"),
            "do_not_reuse_from_site": entity.get("do_not_reuse_from_site"),
            "legitscript_certified": entity.get("legitscript_certified"),
            "certification_scope": entity.get("certification_scope"),
            "legitscript_evidence_url": entity.get("legitscript_evidence_url"),
            "legitscript_evidence_note": entity.get("legitscript_evidence_note"),
            "voice_profiles": [
                {"id": item["id"], "label": item["label"], "consent_on_file": item.get("consent_on_file", False)}
                for item in entity.get("voice_profiles") or []
            ],
            "ruleset": ruleset_summary(entity),
        })
    return clinics


def _login(body, token):
    try:
        payload = json.loads(body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return _json(400, {"error": "Send the password as JSON."})
    given = str(payload.get("password") or "")
    if not hmac.compare_digest(given, token):
        return _json(401, {"error": "That password does not match."})
    return _json(200, {"ok": True}, extra={"Set-Cookie": _cookie(_signature(token))})


def _authorized(headers, token):
    raw = headers.get("Cookie") or headers.get("cookie") or ""
    for part in raw.split(";"):
        name, _, value = part.strip().partition("=")
        if name == COOKIE and hmac.compare_digest(value, _signature(token)):
            return True
    return False


def _signature(token):
    return hmac.new(token.encode("utf-8"), b"studio-session-v1", hashlib.sha256).hexdigest()


def _cookie(value, max_age=60 * 60 * 12):
    secure = "; Secure" if os.environ.get("VERCEL") else ""
    return f"{COOKIE}={value}; HttpOnly; SameSite=Lax; Path=/; Max-Age={max_age}{secure}"


def _payload(body):
    if len(body or b"") > MAX_BODY:
        raise ValueError("The request is too large. Send the script, not the video file.")
    try:
        return json.loads((body or b"{}").decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("The form was not valid JSON.") from exc


def _file(name, content_type):
    path = os.path.join(WEB_DIR, name)
    with open(path, "rb") as handle:
        data = handle.read()
    return 200, {"Content-Type": content_type, "X-Robots-Tag": "noindex", "Cache-Control": "no-store"}, data


def _json(status, payload, extra=None):
    headers = {"Content-Type": "application/json; charset=utf-8", "X-Robots-Tag": "noindex", "Cache-Control": "no-store"}
    if extra:
        headers.update(extra)
    return status, headers, json.dumps(payload).encode("utf-8")
