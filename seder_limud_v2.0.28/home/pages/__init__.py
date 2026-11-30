"""The home screen's HTML, one file per page.

  frame       the top bar, the sidebar and the main area around everything
  sidebar     the deck tree (with each deck's questions) and the books tree
  dashboard   the overview (goal, streak, Hebrew calendar / heatmap, today's decks, exams)
  deck        a deck's page              card    a question (view / edit)
  place       a place in the books       add     adding a question as a card
  lists       search results, "מה למדתי"
  exam        exams and practice (imported where used: from .pages import exam)
  anki        the buttons of Anki's own bars; welcome, quick – the first-run page, adding many at once
  common      escaping, data- attributes, icons, number boxes, js_call

Everything shown comes from ../data.py and every text from the collection is
escaped; clicks are handled by ../web/home.js and ../bridge.py.
"""

from __future__ import annotations

from .add import add_page, embed_page
from .card import card_page
from .common import icon, js_call
from .dashboard import dashboard, heatmap_html, month_html
from .deck import deck_page
from .frame import frame
from .lists import leeches_page, search_page, studied_page
from .place import place_page
from .reader import reader_page
from .sidebar import book_children_html, books_html, deck_cards_html, deck_tree_html

__all__ = ["add_page", "embed_page", "card_page", "icon", "js_call", "dashboard", "heatmap_html", "month_html", "deck_page",
           "frame", "search_page", "studied_page", "leeches_page", "reader_page", "place_page", "book_children_html", "books_html",
           "deck_cards_html", "deck_tree_html"]
