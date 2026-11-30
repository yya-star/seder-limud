"""The place of a question is a tag:  מקום::<book id>::<key>   e.g.  מקום::kiddushin::41a

The same format as "בור סוד", so questions placed there keep their places. A key
with ":" (סימן:סעיף, "92:1") is written with "_" in the tag ("92_1"), since Anki
tags can't hold ":". A question may have more than one place.
Nothing here depends on Anki.
"""

from __future__ import annotations

from typing import Iterable

PREFIX = "מקום::"


def parse_tag(tag: str) -> tuple[str, str] | None:
    """"מקום::kiddushin::41a" → ("kiddushin", "41a"); anything else → None."""
    if not tag.startswith(PREFIX):
        return None
    rest = tag[len(PREFIX):].split("::")
    if len(rest) != 2 or not rest[0] or not rest[1]:
        return None
    return rest[0], rest[1].replace("_", ":")


def make_tag(book: str, key: str) -> str:
    return f"{PREFIX}{book}::{key.replace(':', '_')}"


def places_of(tags: Iterable[str]) -> list[tuple[str, str]]:
    return [p for p in (parse_tag(t) for t in tags) if p]


def first_place(tags: Iterable[str]) -> tuple[str, str] | None:
    return next(iter(places_of(tags)), None)


def without_places(tags: Iterable[str]) -> list[str]:
    return [t for t in tags if not parse_tag(t)]


