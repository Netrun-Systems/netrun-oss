"""DEE Taxonomy — 39 profiles loaded from the canonical JSON and compiled into DEEProfile objects."""

import json
from importlib import resources

from .types import DEEProfile

_TAXONOMY_FILE = "dee-comprehensive-taxonomy.json"

# Category keys in the JSON mapped to our category labels and profile ordering
_CATEGORY_MAP = [
    ("PRIMARY EMOTIONS (Ekman Basic 6 + expansions)", "primary", [
        "Joy/Happiness", "Sadness", "Anger", "Fear", "Surprise", "Disgust",
    ]),
    ("SECONDARY EMOTIONS (Plutchik combinations + social)", "secondary", [
        "Trust", "Anticipation", "Love/Affection", "Guilt/Shame",
        "Envy/Jealousy", "Empathy/Compassion", "Contempt",
    ]),
    ("COMPLEX/COGNITIVE EMOTIONS (Barrett constructionist + OCC)", "complex", [
        "Pride", "Curiosity", "Boredom/Tedium", "Confusion/Uncertainty",
        "Determination/Resolve", "Resignation/Acceptance", "Suspicion/Distrust",
        "Awe/Reverence", "Playfulness/Humor", "Nostalgia", "Urgency/Pressure",
        "Protectiveness",
    ]),
    ("ADDITIONAL EMOTIONS (Gap Analysis \u2014 Frameworks Coverage)", "additional", [
        "Depression", "Calm", "Relaxation", "Alertness", "Submission",
        "Disconnection", "Vulnerability", "Yearning", "Inspiration",
        "Focused", "Gratification", "Sorry-For", "Flirtatious", "Pain",
    ]),
]


def _load_taxonomy() -> tuple[dict[str, DEEProfile], list[DEEProfile]]:
    """Load taxonomy from the JSON bundled with the package and build DEEProfile objects."""
    try:
        text = resources.files(__package__).joinpath(_TAXONOMY_FILE).read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"netrun-dee: bundled taxonomy {_TAXONOMY_FILE} is missing from the "
            "installed package; reinstall netrun-dee"
        ) from exc
    raw = json.loads(text)

    profiles_dict: dict[str, DEEProfile] = {}
    profiles_list: list[DEEProfile] = []
    idx = 1

    for cat_key, category, profile_names in _CATEGORY_MAP:
        for name in profile_names:
            profile_id = f"DEE-{idx:02d}"

            try:
                data = raw[cat_key][name]
            except KeyError as exc:
                raise RuntimeError(
                    f"netrun-dee: taxonomy JSON has no profile {name!r} under {cat_key!r}"
                ) from exc
            profile = DEEProfile(
                id=profile_id,
                name=name,
                category=category,
                valence=float(data['valence']),
                arousal=float(data['arousal']),
                dominance=float(data['dominance']),
                variants=data.get('variants', []),
                behavioral_markers=data.get('behavioral_markers', ''),
                llm_triggers=data.get('LLM_triggers', ''),
                creative_use=data.get('creative_use', ''),
            )

            profiles_dict[profile_id] = profile
            profiles_list.append(profile)
            idx += 1

    return profiles_dict, profiles_list


DEE_PROFILES, DEE_PROFILES_LIST = _load_taxonomy()


def get_dee_profile(profile_id: str) -> DEEProfile | None:
    """Look up a DEE profile by ID (e.g., 'DEE-01')."""
    return DEE_PROFILES.get(profile_id)
