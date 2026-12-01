import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_PATH = os.path.join(ROOT, "compliance", "rules.json")
ENTITIES_PATH = os.path.join(ROOT, "compliance", "entities.json")
PRESETS_PATH = os.path.join(ROOT, "compliance", "presets.json")
TEMPLATES_PATH = os.path.join(ROOT, "compliance", "templates.json")
WEB_DIR = os.path.join(ROOT, "web")
