"""Fictional place names for research brands."""

from hashlib import sha256
from itertools import count


_ROOTS = ("Arven", "Föhren", "Lärchen", "Falken", "Silber", "Nebel", "Sonnen", "Hasel",
          "Dachs", "Birken", "Tannen", "Adler", "Hirsch", "Linden", "Wolken", "Amsel")
_PLACES = ("matt", "egg", "fluh", "ried", "halde", "grat", "tal", "rain", "au", "horn", "weid", "fels")
_STYLES = {
    "beer": ("Bräu", "Goldbier", "Bergbier", "Sud"),
    "alkoholfrei": ("Bräu Alkoholfrei", "Frei", "Bergbier Alkoholfrei", "Null"),
    "wine": ("Cuvée", "Sélection", "Rebgut", "Réserve"),
    "spirits": ("Edelbrand", "Distillat", "Kräutergeist", "Berggeist"),
    "softdrinks": ("Blitz", "Sprudel", "Limo", "Fruchtperle"),
    "water": ("Quell", "Cristal", "Bergquell", "Mineral"),
}


def brand_name(seed: int, firm_id: str, number: int, category: str, used: set[str]) -> str:
    styles = _STYLES.get(category, ("Auslese",))
    start = int.from_bytes(sha256(f"{seed}:{firm_id}:{number}".encode()).digest()[:8], "big")
    size = len(_ROOTS) * len(_PLACES) * len(styles)
    # Probe every combination before adding a series number.
    for offset in count():
        series, index = divmod(offset, size)
        place, style = divmod((start + index) % size, len(styles))
        root, ending = divmod(place, len(_PLACES))
        name = f"{_ROOTS[root]}{_PLACES[ending]} {styles[style]}"
        if series:
            name += f" Nr. {series + 1}"
        if name not in used:
            return name
