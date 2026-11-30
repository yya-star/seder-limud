"""An exam or practice session – pure logic, nothing here touches Anki's schedule.

  exam      each question once, marked ידעתי (1) / חצי (0.5) / לא ידעתי (0); a score at the end
  practice  a question not known comes back a little later, until every question is known
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

GAP = {0.0: 3, 0.5: 6}  # practice: how many questions later a missed one comes back


def grade_label(pct: float) -> str:
    if pct >= 95:
        return "מצוין!"
    if pct >= 85:
        return "טוב מאוד"
    if pct >= 70:
        return "טוב"
    if pct >= 55:
        return "כמעט – כדאי לחזור"
    return "צריך עוד חזרה"


@dataclass
class Session:
    cids: list[int]
    title: str
    mode: str = "exam"  # exam / practice
    queue: list[int] = field(default_factory=list)
    results: list[tuple[int, float]] = field(default_factory=list)  # exam: (card, score) in order
    attempts: dict[int, int] = field(default_factory=dict)  # practice
    first_try: dict[int, float] = field(default_factory=dict)  # practice
    known: set[int] = field(default_factory=set)
    mc: dict[int, tuple[str, str]] = field(default_factory=dict)  # card → (chosen, correct) as text
    state: str = "question"  # question / answer / graded / done
    started: float = field(default_factory=time.time)
    ended: float = 0.0

    def __post_init__(self) -> None:
        if not self.queue:
            self.queue = list(self.cids)
        if not self.queue:
            self.state = "done"

    @property
    def practice(self) -> bool:
        return self.mode == "practice"

    @property
    def current(self) -> int | None:
        return self.queue[0] if self.queue and self.state != "done" else None

    def show_answer(self) -> None:
        if self.state == "question":
            self.state = "answer"

    def grade(self, score: float) -> None:
        """Mark the question shown; it stays on screen as "graded" until next()."""
        if self.state not in ("question", "answer") or not self.queue:
            return
        cid = self.queue.pop(0)
        self.state = "graded"
        if not self.practice:
            self.results.append((cid, score))
            return
        self.attempts[cid] = self.attempts.get(cid, 0) + 1
        self.first_try.setdefault(cid, score)
        if score >= 1:
            self.known.add(cid)
        else:
            self.queue.insert(min(len(self.queue), GAP.get(score, 3)), cid)

    def next(self) -> None:
        if self.state != "graded":
            return
        if self.queue:
            self.state = "question"
        else:
            self.finish()

    def finish(self) -> None:
        if self.state != "done":
            self.state = "done"
            self.ended = time.time()

    # ---- numbers for the screen

    def progress(self) -> tuple[int, int]:
        """(done, total) – practice counts the questions already known."""
        if self.practice:
            return len(self.known), len(self.cids)
        return len(self.results), len(self.cids)

    def missed(self) -> list[int]:
        if self.practice:
            return [c for c, s in self.first_try.items() if s < 1]
        return [c for c, s in self.results if s < 1]

    def summary(self) -> dict:
        minutes = round(((self.ended or time.time()) - self.started) / 60)
        if self.practice:
            total = len(self.first_try)
            first = sum(1 for s in self.first_try.values() if s >= 1)
            pct = 100 * first / total if total else 0.0
            hard = sorted(((c, n) for c, n in self.attempts.items() if n > 1), key=lambda x: -x[1])
            return dict(mode="practice", total=total, first=first, again=total - first, pct=round(pct),
                        all_known=not self.queue, hard=hard, minutes=minutes, missed=self.missed())
        total = len(self.results)
        score = 100 * sum(s for _c, s in self.results) / total if total else 0.0
        return dict(mode="exam", total=total, score=round(score, 1), label=grade_label(score) if total else "",
                    knew=sum(1 for _c, s in self.results if s >= 1),
                    half=sum(1 for _c, s in self.results if s == 0.5),
                    bad=sum(1 for _c, s in self.results if s == 0), minutes=minutes, missed=self.missed(),
                    results=list(self.results))
