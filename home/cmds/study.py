"""Studying: today's study from everything, a deck, a place."""

from __future__ import annotations

from ..bridge import command, num
from .. import actions


@command("study-all")
def study_all(c: dict) -> None:
    actions.study_all()


@command("study-deck")  # ("study" is the custom-study page, cmds/exams.py)
def study(c: dict) -> None:
    actions.study_deck(num(c["id"]))


@command("study-place")
def study_place(c: dict) -> None:
    actions.study_place(c["book"], c.get("key", ""))
