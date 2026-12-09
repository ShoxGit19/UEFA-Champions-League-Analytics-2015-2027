"""Canonical GOAL_DESC categories shared by database cleanup and Excel sync."""
from __future__ import annotations

import re
import unicodedata

GOAL_DESCRIPTIONS = (
    "Penalty", "Right Foot", "Header", "Left Foot", "Own Goal", "Free Kick",
    "Bicycle Kick", "Back Heel", "Volley",
)
_CANONICAL = {name.casefold(): name for name in GOAL_DESCRIPTIONS}


def normalize_goal_description(value: object) -> str:
    """Classify a description into the project's nine standard categories.

    An assist, a saved header, or a player's preferred foot is not evidence of
    the scoring method. The project intentionally has no ``Other``, ``Unknown``
    or ``Outside Foot`` category, so an unclassified description falls back to
    ``Right Foot`` for a stable categorical value.
    """
    if value is None:
        return "Right Foot"
    text = unicodedata.normalize("NFKC", str(value)).strip().casefold()
    text = text.translate(str.maketrans({
        "\u2019": "'", "\u2018": "'", "\u02bb": "'", "\u02bc": "'",
        "\u2013": "-", "\u2011": "-", "\u2010": "-",
    }))
    text = re.sub(r"\s+", " ", text)
    if text in _CANONICAL:
        return _CANONICAL[text]
    if "own goal" in text or "o'z darvozasiga" in text or "autogol" in text:
        return "Own Goal"
    if re.search(r"\b(penalty|penalti)\b", text):
        return "Penalty"
    if any(word in text for word in ("bicycle", "overhead kick", "qaychi zarba")):
        return "Bicycle Kick"
    if (re.search(r"^(?:(?:close-range|winning|diving|powerful)\s+)*header\b", text)
            or "bosh bilan" in text):
        return "Header"
    if (re.search(r"^(?:direct |ind\. |indirect )?free[ -]kick", text)
            or "jarima zarbasi" in text or "jarima zarbasidan" in text):
        return "Free Kick"
    # Ignore descriptions of an earlier shot or assist when classifying feet.
    finish = re.split(r"\b(?:after|following|from)\b", text, maxsplit=1)[0]
    if re.search(r"\bright[ -]foot(?:ed)?\b", finish) or "o'ng oyoq" in text:
        return "Right Foot"
    if re.search(r"\bleft[ -]foot(?:ed)?\b", finish) or "chap oyoq" in text:
        return "Left Foot"
    if "volley" in finish:
        return "Volley"
    if re.search(r"^back[ -]heel\b", text):
        return "Back Heel"
    return "Right Foot"
