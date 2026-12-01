import json
import os

from studio.paths import ENTITIES_PATH, PRESETS_PATH, RULES_PATH, TEMPLATES_PATH


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_rules(path=None):
    return load_json(path or RULES_PATH)


def load_entities(path=None):
    data = load_json(path or ENTITIES_PATH)
    clinics = {}
    for clinic in data.get("clinics", []):
        clinics[clinic["id"]] = clinic
    return clinics


def load_presets(path=None):
    return load_json(path or PRESETS_PATH)


def load_templates(path=None):
    data = load_json(path or TEMPLATES_PATH)
    return {item["id"]: item for item in data.get("templates", [])}


def preset_by_id(preset_id, path=None):
    data = load_presets(path)
    presets = data["presets"]
    if preset_id not in presets:
        known = ", ".join(sorted(presets))
        raise KeyError(f"Unknown preset '{preset_id}'. Use one of: {known}.")
    return presets[preset_id]
