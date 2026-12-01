"""Ad-policy and brand gate. Reads compliance/rules.json and compliance/entities.json."""
import os
import re
from urllib.parse import urlparse

from studio.load import load_entities, load_presets, load_rules
from studio.onboarding import validate_onboarding


def evaluate(package, rules=None, entities=None, mode=None):
    rules = rules or load_rules()
    entities = entities or load_entities()
    mode = mode or package.get("mode") or "export"
    failures = []
    warnings = []
    entity_id = package.get("entity_id")
    entity = entities.get(entity_id) if entity_id else None
    if not entity:
        return _result(False, entity_id, "unknown", [
            {
                "id": "entity",
                "severity": "fail",
                "message": "Pick a clinic. Ready profiles are Irving Health & Wellness Clinic (ihwc) and Naperville Health & Wellness Clinic (naperville).",
            }
        ], [])

    certified = bool(entity.get("legitscript_certified"))
    ruleset = "legitscript" if certified else "strict"
    text = collect_text(package)
    topics = inferred_topics(text, package, rules)

    failures.extend(_personal_attributes(text, rules))
    failures.extend(_phrase_hits(text, rules.get("body_shame_phrases") or [], "body_shame",
        "This line shames a body. Meta does not allow ads that attack someone's appearance. Talk about the visit instead."))
    failures.extend(_before_after(text, rules))
    failures.extend(_phrase_hits(text, rules.get("guarantee_phrases") or [], "guarantee",
        "Take out the guarantee. Do not promise a result, a cure, or that this will work."))
    failures.extend(_phrase_hits(text, rules.get("cure_phrases") or [], "cure",
        "Take out cure language. Do not say the clinic cures a condition."))
    failures.extend(_unrealistic(text, rules))
    failures.extend(_fda_and_safe(text, rules))
    failures.extend(_rx_names(text, rules, entity, certified, package))
    failures.extend(_equivalence(text, rules))
    failures.extend(_testimonial(text, package, rules))
    failures.extend(_hipaa(text, package, entity, rules))
    failures.extend(_foreign_brands(text, entity, rules))
    failures.extend(_entity_term_bans(text, entity, rules))
    failures.extend(_hrt(text, topics, rules))
    failures.extend(_targeting(text, topics, package, rules))
    failures.extend(_landing(package, entity, mode))
    warnings.extend(_partner_warnings(text, entity))
    warnings.extend(_scope_warnings(text, rules, entity, certified))

    if mode == "export":
        failures.extend(validate_onboarding(package, rules, entities))
        failures.extend(_logo(package, entity, entities, rules))
        failures.extend(_safe_zone(package))
    else:
        if not package.get("footage"):
            warnings.append({
                "id": "footage_later",
                "severity": "warn",
                "message": "Footage is not attached yet. Add this clinic's own footage when you review the ad. The original render command is not stopped.",
            })
        if not (package.get("voice") or {}).get("mode"):
            warnings.append({
                "id": "voice_later",
                "severity": "warn",
                "message": "Voice is not chosen yet. Pick a profile or a reference recording when you review the ad. The original render command is not stopped.",
            })

    # De-duplicate by id + message
    failures = _unique(failures)
    warnings = _unique(warnings)
    return _result(not failures, entity["id"], ruleset, failures, warnings, topics)


def collect_text(package):
    parts = [package.get("script") or ""]
    for key in ("captions", "on_screen_text"):
        for item in package.get(key) or []:
            parts.append(item if isinstance(item, str) else str(item))
    end_card = package.get("end_card") or {}
    for key in ("cta", "phone", "address", "line", "disclaimer"):
        if end_card.get(key):
            parts.append(str(end_card[key]))
    for beat in package.get("beats") or []:
        if beat.get("text"):
            parts.append(beat["text"])
    for line in package.get("lines") or []:
        if line.get("text"):
            parts.append(line["text"])
        if line.get("caption"):
            parts.append(line["caption"])
    disclaimer = package.get("testimonial_disclaimer") or ""
    if disclaimer:
        parts.append(disclaimer)
    return "\n".join(parts)


def inferred_topics(text, package, rules):
    topics = {str(item).lower() for item in (package.get("topics") or [])}
    low = text.lower()
    for name, hints in (rules.get("topic_hints") or {}).items():
        if any(hint.lower() in low for hint in hints):
            topics.add(name)
    if "hrt" in topics:
        topics.add("hormone")
    return topics


def ruleset_summary(entity):
    certified = bool(entity.get("legitscript_certified"))
    if certified:
        return {
            "name": "LegitScript profile",
            "unlocks": [
                "Prescription and telehealth wording can pass only with a licensed-provider disclaimer, age 18 or older, and a target country of the US, Canada, or New Zealand.",
                "Drug names still have to be ones this clinic actually offers. Brand-equivalence lines (such as 'same as Ozempic') stay blocked.",
            ],
            "still_blocks": [
                "You or your tied to a condition or weight",
                "Before-and-after and guaranteed or cure claims",
                "Body shaming",
                "Unqualified safe or FDA-approved claims",
                "Testimonials without a typical-results line",
                "Patient data",
                "Another clinic's name, the Focus Health ribbon, or an FH badge",
                "Stock footage",
            ],
            "scope_note": entity.get("legitscript_evidence_note") or "",
        }
    return {
        "name": "Strict profile",
        "unlocks": [
            "Talk about the visit, the people, and the place. Do not name a prescription drug.",
        ],
        "still_blocks": [
            "Prescription drug names, including semaglutide, tirzepatide, Ozempic, Wegovy, Mounjaro, Zepbound, and Botox",
            "Every block in the certified profile still applies here too",
        ],
        "scope_note": "This clinic is not marked LegitScript-certified, so the strict wording stays on.",
    }


def _personal_attributes(text, rules):
    spec = rules["personal_attributes"]
    masked = _mask(text, spec.get("mask_phrases") or [])
    conditions = sorted(spec.get("conditions") or [], key=len, reverse=True)
    if not conditions:
        return []
    cond = "|".join(re.escape(item) for item in conditions)
    you = r"(?:you|your|youre|you're|yourself)"
    window = int(spec.get("window_words") or 5)
    forward = re.compile(rf"\b{you}\b(?:\W+\w+){{0,{window}}}?\W+\b(?:{cond})\b", re.I)
    backward = re.compile(rf"\b(?:{cond})\b(?:\W+\w+){{0,{window}}}?\W+\b{you}\b", re.I)
    hits = []
    for cre in (forward, backward):
        for match in cre.finditer(masked):
            hits.append(match.group(0))
    if not hits:
        return []
    sample = hits[0].strip()
    return [{
        "id": "personal_attributes",
        "severity": "fail",
        "message": (
            f"Personal attributes: \"{sample}\" ties you or your to a health condition or weight. "
            "Meta does not allow that. Say what the clinic offers, for example a consultation, instead of describing the viewer's body."
        ),
    }]


def _before_after(text, rules):
    failures = _phrase_hits(text, rules.get("before_after_phrases") or [], "before_after",
        "Before-and-after is blocked in this studio, including side-by-side transformations. Show the consult instead.")
    if failures:
        return failures
    if re.search(r"\bbefore\b(?:\W+\w+){0,4}\W+\bafter\b", text, re.I):
        return [{
            "id": "before_after",
            "severity": "fail",
            "message": "Before-and-after is blocked in this studio. Show the consult instead.",
        }]
    return []


def _unrealistic(text, rules):
    failures = _phrase_hits(text, rules.get("unrealistic_phrases") or [], "unrealistic",
        "This promises a specific or easy result. Take out pound totals, overnight claims, and 'no diet' lines unless a substantiated typical-results disclaimer carries the real number.")
    if re.search(r"\b(?:lose|lost|drop|dropped)\s+\d+\s*(?:pounds|lbs)\b", text, re.I):
        failures.append({
            "id": "unrealistic_pounds",
            "severity": "fail",
            "message": "A pound claim needs a typical-results line you can substantiate. Do not put a dramatic number on the ad by itself.",
        })
    return failures


def _fda_and_safe(text, rules):
    spec = rules["fda_safe"]
    treatment = "|".join(re.escape(word) for word in spec["treatment_words"])
    failures = []
    for sentence in _sentences(text):
        if re.search(r"fda[-\s]?approved", sentence, re.I):
            if re.search(r"\b(not|no|never|isn't|isnt|aren't|arent)\b", sentence, re.I):
                continue
            failures.append({
                "id": "fda_approved",
                "severity": "fail",
                "message": "Do not say FDA-approved unless that exact product has that status. Compounded medicines are not FDA-approved. A denial ('not FDA-approved') is allowed.",
            })
        if re.search(r"\bsafe\b", sentence, re.I) and re.search(rf"\b(?:{treatment})\b", sentence, re.I):
            if re.search(r"\b(not|no|never)\b.{0,20}\bsafe\b|\bsafe\b.{0,12}\bnot\b", sentence, re.I):
                continue
            failures.append({
                "id": "unqualified_safe",
                "severity": "fail",
                "message": "Do not call a treatment or a drug unqualifiedly safe. Describe the visit and who provides it.",
            })
    return _unique(failures)


def _rx_names(text, rules, entity, certified, package):
    hits = _find_terms(text, rules.get("rx_drug_names") or [])
    if not hits:
        return []
    pretty = ", ".join(hits)
    if not certified:
        return [{
            "id": "rx_uncertified",
            "severity": "fail",
            "message": (
                f"This clinic is on the strict ruleset, so the ad cannot name a prescription drug ({pretty}). "
                "Describe the consultation. LegitScript plus Meta's own authorization is what unlocks drug names, and this profile is not marked certified."
            ),
        }]
    failures = []
    blob = text.lower()
    if not any(phrase in blob for phrase in rules.get("rx_disclaimer_phrases") or []):
        failures.append({
            "id": "rx_disclaimer",
            "severity": "fail",
            "message": (
                f"Naming {pretty} is only allowed for a certified clinic when the ad also tells people to consult a licensed provider or that a valid prescription is required."
            ),
        })
    targeting = package.get("targeting") or {}
    age = targeting.get("age_min")
    if age is None or int(age) < 18:
        failures.append({
            "id": "rx_age",
            "severity": "fail",
            "message": "Prescription-drug ads have to be targeted to people 18 and older. Add that targeting note.",
        })
    countries = [str(item).upper() for item in (targeting.get("countries") or [])]
    allowed = set(rules.get("rx_allowed_countries") or [])
    if not countries or any(country not in allowed for country in countries):
        failures.append({
            "id": "rx_country",
            "severity": "fail",
            "message": "Prescription-drug ads on Meta, as published for this check, are limited to the United States, Canada, and New Zealand, and only where this clinic is actually certified. Set the target country.",
        })
    return failures


def _equivalence(text, rules):
    return _phrase_hits(text, rules.get("rx_brand_equivalence_phrases") or [], "rx_equivalence",
        "Do not describe a compounded medicine as the brand-name drug, a generic of that brand, or FDA-approved. FDA has told telehealth companies those claims are misleading.")


def _testimonial(text, package, rules):
    low = text.lower()
    triggered = bool(package.get("testimonial")) or any(phrase in low for phrase in rules.get("testimonial_triggers") or [])
    template = package.get("template_id")
    if template == "testimonial_disclaimer":
        triggered = True
    if not triggered:
        return []
    disclaimer = " ".join([
        package.get("testimonial_disclaimer") or "",
        (package.get("end_card") or {}).get("disclaimer") or "",
        text,
    ]).lower()
    if any(phrase in disclaimer for phrase in rules.get("typical_results_phrases") or []):
        return []
    weak = any(phrase in disclaimer for phrase in rules.get("weak_disclaimer_phrases") or [])
    if weak:
        return [{
            "id": "testimonial_disclaimer",
            "severity": "fail",
            "message": "A testimonial is in this ad, and the only disclaimer is that results vary or are not typical. Name the typical result in the ad. 'Results may vary' does not pass this check.",
        }]
    return [{
        "id": "testimonial_disclaimer",
        "severity": "fail",
        "message": "This ad uses a testimonial or a first-person result. Add a typical-results line you can substantiate, in the ad itself, not only in a footnote that says results vary.",
    }]


def _hipaa(text, package, entity, rules):
    failures = _phrase_hits(text, rules.get("hipaa_phrases") or [], "hipaa",
        "This looks like patient-chart language. Do not put patient data in an ad.")
    if re.search(r"\b\d{3}-\d{2}-\d{4}\b", text):
        failures.append({
            "id": "hipaa_ssn",
            "severity": "fail",
            "message": "This looks like a social security number. Take it out. Patient data does not belong in an ad.",
        })
    clinic_email = set()
    for key in ("email",):
        if entity.get(key):
            clinic_email.add(entity[key].lower())
    website = entity.get("website") or ""
    host = urlparse(website).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    for email in re.findall(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, re.I):
        if host and email.lower().endswith("@" + host):
            continue
        failures.append({
            "id": "hipaa_email",
            "severity": "fail",
            "message": "A personal or non-clinic email is in the copy. Use the clinic's published address only, and do not put a patient's contact in the ad.",
        })
    clinic_digits = _digits(entity.get("phone") or "")
    for phone in re.findall(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}", text):
        if _digits(phone) != clinic_digits:
            failures.append({
                "id": "hipaa_phone",
                "severity": "fail",
                "message": "A phone number in the ad is not this clinic's published number. Remove it.",
            })
    return _unique(failures)


def _foreign_brands(text, entity, rules):
    failures = []
    low = text.lower()
    for phrase in rules.get("forbidden_brand_phrases") or []:
        if phrase.lower() in low:
            failures.append({
                "id": "focus_health_brand",
                "severity": "fail",
                "message": "Use this location's own name and logo. Do not use the Focus Health ribbon, a circular FH badge, or the Focus Health name on the ad.",
            })
            break
    for phrase in entity.get("forbidden_brands") or []:
        if phrase.lower() in ("focus health",):
            continue
        if phrase.lower() in low:
            failures.append({
                "id": "other_clinic",
                "severity": "fail",
                "message": f"This ad is for {entity['name']}. '{phrase}' is a different location. Each clinic only uses its own branding.",
            })
    return failures


def _entity_term_bans(text, entity, rules):
    failures = []
    low = text.lower()
    for ban in rules.get("entity_term_bans") or []:
        if ban.get("entity_id") != entity.get("id"):
            continue
        for term in ban.get("terms") or []:
            if re.search(rf"\b{re.escape(term)}\b", low, re.I):
                failures.append({
                    "id": f"ban_{entity['id']}_{term}",
                    "severity": "fail",
                    "message": ban.get("message") or f"{term} is not allowed for {entity['name']}.",
                })
    return failures


def _hrt(text, topics, rules):
    if "hormone" not in topics and "hrt" not in topics:
        return []
    failures = _phrase_hits(text, rules.get("hrt_banned_phrases") or [], "hrt_wording",
        "Hormone ads in this studio cannot mention ZO, a street address, oral forms, pellets, or bioidentical claims. Talk about the consult.")
    for token in rules.get("hrt_banned_tokens") or []:
        if re.search(rf"(?<![A-Za-z]){re.escape(token)}(?![A-Za-z])", text):
            failures.append({
                "id": "hrt_zo",
                "severity": "fail",
                "message": "Hormone visuals cannot mention ZO. Leave that name off the ad.",
            })
    if re.search(
        r"\b\d{1,6}\s+[A-Za-z0-9.'-]+\s+(?:street|st|avenue|ave|boulevard|blvd|road|rd|drive|dr|lane|ln|suite|ste)\b",
        text,
        re.I,
    ):
        failures.append({
            "id": "hrt_address",
            "severity": "fail",
            "message": "Hormone visuals cannot show a street address. Keep the address off this ad.",
        })
    return failures


def _targeting(text, topics, package, rules):
    needs_age = bool(topics & {"weight", "cosmetic", "hormone"}) or bool(_find_terms(text, rules.get("rx_drug_names") or []))
    if not needs_age:
        return []
    targeting = package.get("targeting") or {}
    age = targeting.get("age_min")
    note = (targeting.get("note") or "").strip()
    if age is None or int(age) < 18 or "18" not in note:
        return [{
            "id": "age_18",
            "severity": "fail",
            "message": "Add an 18+ targeting note. Weight, cosmetic, hormone, and prescription ads in this studio are targeted to people 18 and older.",
        }]
    return []


def _landing(package, entity, mode):
    if mode != "export":
        return []
    url = (package.get("landing_url") or "").strip()
    if not url:
        return [{
            "id": "landing_missing",
            "severity": "fail",
            "message": f"Add the landing page. It has to be on {entity['name']}'s own site ({entity.get('website')}).",
        }]
    site = urlparse(entity.get("website") or "")
    dest = urlparse(url)
    site_host = site.netloc.lower().removeprefix("www.")
    dest_host = dest.netloc.lower().removeprefix("www.")
    if not dest_host or dest_host != site_host:
        return [{
            "id": "landing_domain",
            "severity": "fail",
            "message": f"The landing page has to be on {site_host or 'this clinic’s domain'}. '{dest_host or url}' is a different site. This is a studio rule so the ad and the certified domain stay together.",
        }]
    return []


def _partner_warnings(text, entity):
    warnings = []
    low = text.lower()
    for name in entity.get("partner_names_warn") or []:
        if name.lower() in low:
            warnings.append({
                "id": "partner_name",
                "severity": "warn",
                "message": f"'{name}' is a partner, not the clinic. You can mention a service, but the logo on the ad has to be {entity['name']}'s own mark.",
            })
    return warnings


def _scope_warnings(text, rules, entity, certified):
    if not _find_terms(text, rules.get("rx_drug_names") or []):
        return []
    warnings = []
    if certified and not entity.get("certification_scope_verified"):
        warnings.append({
            "id": "scope_unverified",
            "severity": "warn",
            "message": "LegitScript scope is not confirmed for this clinic. Open the evidence link on the profile and read the live checker before you spend on a drug ad. " + (entity.get("legitscript_evidence_note") or ""),
        })
    if entity.get("meta_rx_authorization") != "authorized":
        warnings.append({
            "id": "meta_authorization",
            "severity": "warn",
            "message": "Meta still requires its own authorization and prescription-drug onboarding, on top of LegitScript, before this ad can run. This profile does not have that authorization recorded. Confirm it in the ad account before you publish.",
        })
    return warnings


def _logo(package, entity, entities, rules):
    path = (package.get("logo_path") or entity.get("logo_lockup_png") or "").strip()
    if not path:
        return [{
            "id": "logo_missing",
            "severity": "fail",
            "message": f"Add {entity['name']}'s own logo. The slot is {entity.get('logo_lockup_png')}. It has to be a clean transparent PNG.",
        }]
    norm = path.replace("\\", "/").lower()
    parent = os.path.basename(os.path.dirname(norm))
    base = os.path.basename(norm)
    eid = entity["id"].lower()
    if parent != eid and not base.startswith(eid):
        return [{
            "id": "logo_slot",
            "severity": "fail",
            "message": f"The logo file is not in {entity['name']}'s slot ({entity.get('logo_lockup_png')}). A clinic never uses another location's logo.",
        }]
    for other in entities.values():
        if other["id"] == entity["id"]:
            continue
        if f"/{other['id'].lower()}/" in f"/{norm}":
            return [{
                "id": "logo_other_clinic",
                "severity": "fail",
                "message": f"That logo path belongs to {other['name']}. Use {entity['name']}'s file.",
            }]
    fragments = list(rules.get("forbidden_logo_fragments") or [])
    fragments.extend((rules.get("logo_partner_fragments") or {}).get(entity["id"]) or [])
    for fragment in fragments:
        if fragment.lower() in norm:
            return [{
                "id": "logo_forbidden",
                "severity": "fail",
                "message": "That file name looks like the Focus Health ribbon, an FH badge, or a partner logo. Use this clinic's own transparent PNG.",
            }]
    if not base.endswith(".png"):
        return [{
            "id": "logo_png",
            "severity": "fail",
            "message": "The logo has to be a PNG with a transparent background, not a JPG or a flat rectangle.",
        }]
    if not os.path.exists(path):
        return [{
            "id": "logo_file",
            "severity": "fail",
            "message": f"The logo file is not in the project yet ({path}). Add this clinic's transparent PNG before you put a logo on an ad. The original render command is not stopped.",
        }]
    if not _has_transparency(path):
        return [{
            "id": "logo_alpha",
            "severity": "fail",
            "message": "That PNG has no transparency. Export a clean transparent logo, not a logo sitting on a white or colored box.",
        }]
    return []


def _safe_zone(package):
    preset_id = package.get("preset") or "9:16"
    try:
        spec = load_presets()["presets"][preset_id]
    except KeyError:
        return [{
            "id": "preset",
            "severity": "fail",
            "message": "Pick a frame: 9:16, 4:5, or 1:1.",
        }]
    height = spec["height"]
    top = height * float(spec["safe_top"])
    bottom = height * (1 - float(spec["safe_bottom"]))
    lines = []
    for line in package.get("lines") or []:
        if line.get("caption") or line.get("text"):
            lines.append(line)
    if not lines and (package.get("captions") or package.get("on_screen_text")):
        return [{
            "id": "safe_zone_unmeasured",
            "severity": "fail",
            "message": "Captions need a vertical position (caption_cy) so the check can keep them out of the Meta safe-zone margins.",
        }]
    failures = []
    for line in lines:
        if line.get("caption_cy") is None:
            failures.append({
                "id": "safe_zone_unmeasured",
                "severity": "fail",
                "message": "Each caption needs caption_cy so it stays out of the top and bottom margins.",
            })
            break
        cy = float(line["caption_cy"])
        if cy - 36 < top or cy + 36 > bottom:
            failures.append({
                "id": "safe_zone",
                "severity": "fail",
                "message": (
                    f"A caption sits too close to the edge for {preset_id} "
                    f"(keep the text between {int(top)}px and {int(bottom)}px on a {height}px frame). "
                    "On 9:16 that is the top 14 percent and the bottom 20 percent."
                ),
            })
            break
    return failures


def _has_transparency(path):
    from PIL import Image
    with Image.open(path) as image:
        if image.mode in ("RGBA", "LA"):
            low, high = image.getchannel("A").getextrema()
            return low < 255
        if image.mode == "P" and "transparency" in image.info:
            return True
    return False


def _phrase_hits(text, phrases, rule_id, message):
    low = text.lower()
    for phrase in phrases:
        if phrase.lower() in low:
            return [{"id": rule_id, "severity": "fail", "message": message}]
    return []


def _find_terms(text, terms):
    found = []
    for term in terms:
        if re.search(rf"\b{re.escape(term)}\b", text, re.I):
            found.append(term)
    return found


def _mask(text, phrases):
    masked = text
    for phrase in sorted(phrases, key=len, reverse=True):
        masked = re.sub(re.escape(phrase), " ", masked, flags=re.I)
    return masked


def _sentences(text):
    parts = re.split(r"[\n.!?]+", text)
    return [part.strip() for part in parts if part.strip()]


def _digits(value):
    return re.sub(r"\D", "", value or "")


def _unique(items):
    seen = set()
    out = []
    for item in items:
        key = (item.get("id"), item.get("message"))
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _result(ok, entity_id, ruleset, failures, warnings, topics=None):
    return {
        "pass": ok,
        "entity_id": entity_id,
        "ruleset": ruleset,
        "topics": sorted(topics or []),
        "failures": failures,
        "warnings": warnings,
    }


def format_report(result):
    lines = ["PASS" if result["pass"] else "FAIL", f"Clinic: {result.get('entity_id')}", f"Ruleset: {result.get('ruleset')}"]
    for item in result.get("failures") or []:
        lines.append(f"FAIL  {item['message']}")
    for item in result.get("warnings") or []:
        lines.append(f"FLAG  {item['message']}")
    if result["pass"] and not result.get("warnings"):
        lines.append("Nothing in this package tripped the gate.")
    return "\n".join(lines)
