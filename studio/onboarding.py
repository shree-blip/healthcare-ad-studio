"""Footage and voice must be answered before a render. Stock footage never qualifies."""
import os
from urllib.parse import urlparse

from studio.load import load_entities, load_rules


def _host(url):
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def _entity_hosts(entity):
    hosts = set()
    site = entity.get("website") or ""
    if site:
        hosts.add(_host(site))
    return hosts


def validate_onboarding(package, rules=None, entities=None):
    """Return a list of failure dicts. Empty means the render may continue."""
    rules = rules or load_rules()
    entities = entities or load_entities()
    entity_id = package.get("entity_id")
    entity = entities.get(entity_id)
    failures = []
    if not entity:
        failures.append(_fail(
            "entity",
            "Pick a clinic before you make the ad. The ready clinics are Irving Health & Wellness Clinic and Naperville Health & Wellness Clinic.",
        ))
        return failures

    footage = package.get("footage") or []
    if not footage:
        failures.append(_fail(
            "footage_missing",
            f"Add {entity['name']}'s own footage before any render. Upload a file from their shoots, or paste a Dropbox or Drive link. Generic stock footage is not a stand-in.",
        ))
    allowed = set(rules["allowed_footage_sources"])
    stock_sources = set(rules["stock_sources"])
    stock_hosts = set(rules["stock_link_hosts"])
    link_hosts = set(rules["footage_link_hosts"]) | _entity_hosts(entity)
    for index, item in enumerate(footage, start=1):
        source = (item.get("source") or "").strip().lower()
        kind = (item.get("kind") or "").strip().lower()
        url = (item.get("url") or "").strip()
        filename = (item.get("filename") or item.get("path") or "").strip()
        label = f"Footage {index}"
        if source in stock_sources or source == "stock":
            failures.append(_fail(
                "footage_stock",
                f"{label} is marked as stock. Use this clinic's own shoot, footage they already have, or an AI shot made for this ad. Do not fall back to generic stock.",
            ))
            continue
        if source not in allowed:
            failures.append(_fail(
                "footage_source",
                f"{label} needs a source of clinic_shoot, clinic_archive, or ai_generated. '{source or 'blank'}' is not allowed.",
            ))
        if kind == "link" or url:
            if not url:
                failures.append(_fail("footage_link", f"{label} is a link, but the link is empty."))
                continue
            host = _host(url)
            if any(host == blocked or host.endswith("." + blocked) for blocked in stock_hosts):
                failures.append(_fail(
                    "footage_stock",
                    f"{label} points at a stock library ({host}). Use the clinic's Dropbox, Drive, OneDrive, Box, or their own site.",
                ))
            elif not any(host == allowed_host or host.endswith("." + allowed_host) for allowed_host in link_hosts):
                failures.append(_fail(
                    "footage_link",
                    f"{label} must be a Dropbox, Google Drive, OneDrive, Box, or {entity['name']} link. '{host or 'that link'}' is not one of those.",
                ))
        elif kind == "upload" or filename:
            if not filename:
                failures.append(_fail(
                    "footage_file",
                    f"{label} needs the file name of the clinic footage you are using.",
                ))
            base = os.path.basename(filename).lower()
            if any(token in base for token in ("shutterstock", "getty", "pexels", "stock")):
                failures.append(_fail(
                    "footage_stock",
                    f"{label} looks like a stock file name. Use footage from {entity['name']}.",
                ))
        else:
            failures.append(_fail(
                "footage_answer",
                f"{label} needs either a file from the clinic or a link. A blank row does not count.",
            ))

    voice = package.get("voice") or {}
    mode = (voice.get("mode") or "").strip().lower()
    profiles = {item["id"]: item for item in entity.get("voice_profiles") or []}
    if mode == "profile":
        profile_id = voice.get("profile_id")
        if profile_id not in profiles:
            failures.append(_fail(
                "voice_profile",
                "Pick one of this clinic's voice profiles. Voices are not shared across clinics.",
            ))
        if not voice.get("consent_confirmed"):
            failures.append(_fail(
                "voice_consent",
                "Confirm written consent for this person's voice before you generate it. Natural pace only.",
            ))
    elif mode == "reference":
        if not (voice.get("filename") or voice.get("path")):
            failures.append(_fail(
                "voice_reference",
                "Upload a clean reference recording of the person whose voice you want, or pick a saved profile.",
            ))
        if not voice.get("consent_confirmed"):
            failures.append(_fail(
                "voice_consent",
                "Confirm you have written consent from the person in the reference recording.",
            ))
    else:
        failures.append(_fail(
            "voice_missing",
            "Choose the voice before any render: a saved profile for this clinic, or a clean reference recording for a clone. There is no default voice.",
        ))
    return failures


def _fail(rule_id, message):
    return {"id": rule_id, "severity": "fail", "message": message}
