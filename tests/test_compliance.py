import os
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from studio.compliance import evaluate
from studio.load import load_entities


def _base(**overrides):
    package = {
        "entity_id": "naperville",
        "mode": "draft",
        "script": "Book your free consultation at Naperville Health & Wellness Clinic.",
        "targeting": {"age_min": 18, "countries": ["US"], "note": "Target people 18 and older."},
    }
    package.update(overrides)
    return package


def _ids(result):
    return [item["id"] for item in result["failures"]]


def test_consultation_line_passes():
    result = evaluate(_base())
    assert result["pass"], result["failures"]
    assert result["ruleset"] == "legitscript"


def test_weight_loss_service_line_is_not_a_personal_attribute():
    result = evaluate(_base(script="Book your free weight loss visit at Naperville Health & Wellness Clinic."))
    assert "personal_attributes" not in _ids(result)


def test_you_overweight_fails():
    result = evaluate(_base(script="Are you overweight?\nAre you overweight?"))
    assert "personal_attributes" in _ids(result)
    message = next(item["message"] for item in result["failures"] if item["id"] == "personal_attributes")
    quoted = message.split("ties")[0].lower()
    assert "you overweight" in quoted
    assert quoted.count("overweight") == 1


def test_your_weight_fails():
    result = evaluate(_base(script="We can fix your weight."))
    assert "personal_attributes" in _ids(result)


def test_before_after_and_guarantee_fail():
    result = evaluate(_base(script="A before and after, guaranteed."))
    assert "before_after" in _ids(result)
    assert "guarantee" in _ids(result)


def test_fda_claim_fails_and_denial_passes():
    bad = evaluate(_base(script="This treatment is FDA-approved and safe."))
    assert "fda_approved" in _ids(bad)
    assert "unqualified_safe" in _ids(bad)
    good = evaluate(_base(script="Compounded medication is not FDA-approved."))
    assert "fda_approved" not in _ids(good)


def test_uncertified_clinic_cannot_name_a_drug():
    entities = load_entities()
    entities["naperville"] = dict(entities["naperville"], legitscript_certified=False)
    result = evaluate(_base(script="Ask about semaglutide. Talk with a licensed provider."), entities=entities)
    assert "rx_uncertified" in _ids(result)


def test_certified_drug_name_needs_disclaimer_age_and_country():
    bare = evaluate(_base(script="Semaglutide visits are open."))
    assert "rx_disclaimer" in _ids(bare)
    ready = evaluate(_base(
        script="Semaglutide is discussed at the visit. Talk with a licensed provider. It is not the same product as a brand name.",
    ))
    assert ready["pass"], ready["failures"]
    assert any(item["id"] == "meta_authorization" for item in ready["warnings"])


def test_brand_equivalence_fails_even_when_certified():
    result = evaluate(_base(script="Our program is the same as Ozempic. Talk with a licensed provider."))
    assert "rx_equivalence" in _ids(result)


def test_testimonial_disclaimer_rules():
    story = "I lost the weight I wanted and I feel new."
    missing = evaluate(_base(script=story, testimonial=True))
    assert "testimonial_disclaimer" in _ids(missing)
    weak = evaluate(_base(script=story, testimonial=True, testimonial_disclaimer="Results may vary."))
    assert "testimonial_disclaimer" in _ids(weak)
    strong = evaluate(_base(
        script="A patient story sits here without a pound claim.",
        testimonial=True,
        testimonial_disclaimer="Typical results are a consultation, not a promised number.",
    ))
    assert strong["pass"], strong["failures"]


def test_patient_data_fails():
    result = evaluate(_base(script="Patient name: Alex. SSN 123-45-6789."))
    assert "hipaa" in _ids(result) or "hipaa_ssn" in _ids(result)


def test_other_clinic_and_focus_health_fail():
    result = evaluate(_base(script="Visit ER of Irving, part of Focus Health."))
    assert "other_clinic" in _ids(result)
    assert "focus_health_brand" in _ids(result)


def test_white_rock_blocks_botox_even_if_certified():
    entities = load_entities()
    entities["er-of-white-rock"] = {
        "id": "er-of-white-rock",
        "name": "ER of White Rock",
        "legitscript_certified": True,
        "website": "https://erofwhiterock.com",
        "phone": "(469) 943-2939",
        "logo_lockup_png": "assets/clinics/er-of-white-rock/logo.png",
        "forbidden_brands": [],
        "voice_profiles": [],
        "colors": {},
    }
    result = evaluate({
        "entity_id": "er-of-white-rock",
        "mode": "draft",
        "script": "Botox night at the ER. Talk with a licensed provider.",
        "targeting": {"age_min": 18, "countries": ["US"], "note": "18 and older"},
    }, entities=entities)
    assert any(item["id"].startswith("ban_er-of-white-rock") for item in result["failures"])


def test_hrt_visual_rules():
    result = evaluate(_base(script="Hormone therapy consult at 2272 95th St. ZO pellets and oral bioidentical options."))
    ids = _ids(result)
    assert "hrt_wording" in ids
    assert "hrt_zo" in ids
    assert "hrt_address" in ids


def test_export_blocks_stock_and_missing_voice():
    result = evaluate(_base(
        mode="export",
        footage=[{"kind": "link", "url": "https://www.shutterstock.com/video/123", "source": "stock"}],
        landing_url="https://www.napervillehwclinic.com/",
    ))
    assert "footage_stock" in _ids(result)
    assert "voice_missing" in _ids(result)


def test_logo_must_be_this_clinics_transparent_png():
    with tempfile.TemporaryDirectory() as tmp:
        opaque = os.path.join(tmp, "naperville-box.png")
        clear = os.path.join(tmp, "naperville-logo.png")
        Image.new("RGB", (40, 40), (255, 255, 255)).save(opaque)
        Image.new("RGBA", (40, 40), (44, 126, 169, 0)).save(clear)
        common = dict(
            mode="export",
            landing_url="https://www.napervillehwclinic.com/book",
            footage=[{"kind": "upload", "filename": "naperville-room.mp4", "source": "clinic_archive", "topics": ["clinic"]}],
            voice={"mode": "profile", "profile_id": "provider", "consent_confirmed": True},
            lines=[{"start": 0.1, "end": 1.2, "text": "Book your free consultation.", "caption": "Book your free consultation", "caption_cy": 1380}],
            preset="9:16",
        )
        bad = evaluate(_base(logo_path=opaque, **common))
        assert "logo_alpha" in _ids(bad)
        good = evaluate(_base(logo_path=clear, **common))
        assert good["pass"], good["failures"]


def test_safe_zone_catches_a_caption_in_the_top_band():
    result = evaluate(_base(
        mode="export",
        preset="9:16",
        lines=[{"start": 0.1, "end": 1.0, "text": "Hello", "caption": "Hello", "caption_cy": 80}],
        footage=[{"kind": "upload", "filename": "naperville-room.mp4", "source": "clinic_shoot"}],
        voice={"mode": "reference", "filename": "provider.wav", "consent_confirmed": True},
        landing_url="https://napervillehwclinic.com/",
        logo_path="assets/clinics/naperville/logo.png",
    ))
    assert "safe_zone" in _ids(result) or "logo_file" in _ids(result)
    assert "safe_zone" in _ids(result)


def test_example_creative_passes_draft():
    path = os.path.join(ROOT, "examples", "creative.example.json")
    import json
    with open(path, encoding="utf-8") as handle:
        package = json.load(handle)
    result = evaluate(package)
    assert result["pass"], result["failures"]
