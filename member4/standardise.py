"""Standardise genre tag spelling and list format without changing meaning."""

import json
import re
import unicodedata

MISSING = {"", "na", "n/a", "nan", "none", "null", "[]"}

# Spelling variants that refer to the same tag. Keys and values are lowercase.
SYNONYMS = {
    "dance-pop": "dance pop",
    "hip-hop": "hip hop",
    "hiphop": "hip hop",
    "synth-pop": "synthpop",
    "synth pop": "synthpop",
    "electro-pop": "electropop",
    "electro pop": "electropop",
    "rnb": "r&b",
    "r & b": "r&b",
    "r and b": "r&b",
    "rhythm and blues": "r&b",
    "rhythm & blues": "r&b",
    "drum & bass": "drum and bass",
    "drum n bass": "drum and bass",
    "dnb": "drum and bass",
    "alt-pop": "alternative pop",
    "alt pop": "alternative pop",
    "alt-rock": "alternative rock",
    "alt rock": "alternative rock",
    "indie-pop": "indie pop",
    "indie-rock": "indie rock",
    "indie-folk": "indie folk",
    "lofi": "lo-fi",
    "lo fi": "lo-fi",
    "soundtracks": "soundtrack",
    "film score": "soundtrack",
    "video game": "video game music",
    "videogame music": "video game music",
}


def clean_tag(tag):
    tag = unicodedata.normalize("NFC", str(tag)).casefold().strip()
    tag = re.sub(r"\s+", " ", tag)
    return SYNONYMS.get(tag, tag)


def clean_list(tags):
    out = []
    for tag in tags:
        tag = clean_tag(tag)
        if tag and tag not in MISSING and tag not in out:
            out.append(tag)
    return out


def parse_original(value):
    """Original dataset genres are a comma-separated string."""
    if value is None:
        return []
    text = str(value).strip()
    if text.casefold() in MISSING:
        return []
    return clean_list(part for part in text.split(","))


def parse_json_list(value):
    if value is None:
        return []
    text = str(value).strip()
    if text.casefold() in MISSING:
        return []
    return clean_list(json.loads(text))


def to_json(tags):
    return json.dumps(tags, ensure_ascii=False) if tags else ""
