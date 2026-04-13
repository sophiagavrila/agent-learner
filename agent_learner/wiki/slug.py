from __future__ import annotations

import re
from typing import Iterable

_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_COLLAPSE_DASH = re.compile(r"-+")


def slugify(name: str, *, existing: Iterable[str] = ()) -> str:
    """Deterministic slugify with collision suffix.

    - Lowercase.
    - Non-alphanumeric runs collapse to a single ``-``.
    - Leading/trailing ``-`` stripped.
    - If the resulting slug collides with a member of ``existing``,
      append ``-2``, ``-3``, … until unique.

    ``existing`` should be the iterable of already-used slugs in the target
    directory (without ``.md`` extension).
    """
    base = _NON_ALNUM.sub("-", name.lower())
    base = _COLLAPSE_DASH.sub("-", base).strip("-")
    if not base:
        base = "untitled"

    existing_set = set(existing)
    if base not in existing_set:
        return base

    counter = 2
    while True:
        candidate = f"{base}-{counter}"
        if candidate not in existing_set:
            return candidate
        counter += 1
