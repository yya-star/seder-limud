"""Small line icons (16×16, drawn with a 1.5 stroke) – the same set for the home
screen (as inline SVG) and for menus (as QIcon). Drawn for this add-on."""

from __future__ import annotations

from typing import Any

PATHS = {
    # Torah icons a deck can wear (deck_style) – 2.0.16
    "torah": '<path d="M4.5 3.5h7v9h-7z"/><path d="M4.5 3.5a1.3 1.3 0 0 0-2.6 0v9a1.3 1.3 0 0 0 2.6 0M11.5 3.5a1.3 1.3 0 0 1 2.6 0v9'
             'a1.3 1.3 0 0 1-2.6 0M3.2 2v-.5M3.2 14v.5M12.8 2v-.5M12.8 14v.5M6.5 6h3M6.5 8h3M6.5 10h3"/>',
    "tablets": '<path d="M2.5 13.5V5a2.7 2.7 0 0 1 5.4 0v8.5zM8.1 13.5V5a2.7 2.7 0 0 1 5.4 0v8.5z"/>'
               '<path d="M4 7h2.4M4 9h2.4M4 11h2.4M9.6 7H12M9.6 9H12M9.6 11H12"/>',
    "magen": '<path d="M8 2.2 13 11H3z"/><path d="M8 13.8 3 5h10z"/>',
    "menorah": '<path d="M8 3v9M5 13.5h6M8 12v1.5"/><path d="M8 8c-2.5 0-3.5-1.5-3.5-4.5M8 8c2.5 0 3.5-1.5 3.5-4.5'
               'M8 9.5c-4 0-5.5-2.5-5.5-6M8 9.5c4 0 5.5-2.5 5.5-6M8 6.5c-1.2 0-1.8-.8-1.8-3M8 6.5c1.2 0 1.8-.8 1.8-3"/>',
    "shofar": '<path d="M2.5 12.5c3 0 5-1 7-3.5S12 4 12.5 2.5l1.5 1c-.3 2.2-1.3 4.4-3 6.4S5.5 13.5 3 13.8z"/>',
    "yad": '<path d="M13.5 2.5 6 10M6 10l-1.5 2.5L3 14M6 10l-1-.5M6 10l.5 1"/><path d="M12 2l2 2"/>',
    "gemara": '<path d="M2 3.5c2 0 4.5.3 6 1.5 1.5-1.2 4-1.5 6-1.5v9c-2 0-4.5.3-6 1.5-1.5-1.2-4-1.5-6-1.5z"/>'
              '<path d="M8 5v8.5M4 6.5h2M4 8.5h2M10 6.5h2M10 8.5h2M4.5 10.5h1.5M10 10.5h1.5"/>',
    "temple": '<path d="M2.5 13.5h11M3.5 13.5V7h9v6.5M2.5 7 8 3l5.5 4"/><path d="M6.5 13.5V10a1.5 1.5 0 0 1 3 0v3.5"/>',
    "kos": '<path d="M4.5 2.5h7c0 3.5-1.5 5.5-3.5 5.5S4.5 6 4.5 2.5zM8 8v4.5M5.5 13.5h5"/>',
    "lulav": '<path d="M8 14.5V2M8 5 6 3M8 5l2-2M8 8 5.5 6M8 8l2.5-2M8 11 6 9.5M8 11l2-1.5"/>',
    # icons a deck can wear (deck_style) – 2.0.15
    "star": '<path d="M8 2.5l1.7 3.5 3.8.5-2.8 2.6.7 3.8L8 11.1l-3.4 1.8.7-3.8-2.8-2.6 3.8-.5z"/>',
    "flag": '<path d="M3.5 14V2.5M3.5 3h8l-1.8 3 1.8 3h-8"/>',
    "heart": '<path d="M8 13.5S2.5 10 2.5 6.3A2.8 2.8 0 0 1 8 5a2.8 2.8 0 0 1 5.5 1.3C13.5 10 8 13.5 8 13.5z"/>',
    "crown": '<path d="M2.5 11.5 3.5 5l2.8 3L8 3.5 9.7 8l2.8-3 1 6.5z"/><path d="M3.5 13.5h9"/>',
    "tower": '<path d="M6 14l.8-8h2.4l.8 8M5 14h6M6.5 6h3M7 6V4h2v2M8 2v2"/><path d="M4 4.5 2.5 3.5M12 4.5l1.5-1"/>',
    "leaf": '<path d="M3 13c0-6 4-9.5 10-10-.5 6-4 10-10 10z"/><path d="M3 13 9 7"/>',
    "flame": '<path d="M8 14c-2.5 0-4-1.7-4-4 0-3 3-4 3-7 2 1 5 3.5 5 7 0 2.3-1.5 4-4 4z"/><path d="M8 14c-1 0-1.6-.8-1.6-1.8C6.4 11 8 10 8 10s1.6 1 1.6 2.2c0 1-.6 1.8-1.6 1.8z"/>',
    "moon": '<path d="M12.5 10.5A5.5 5.5 0 0 1 5.5 3.5a5.5 5.5 0 1 0 7 7z"/>',
    "scroll": '<path d="M4.5 3.5h7v8a1.5 1.5 0 0 0 1.5 1.5H5a1.5 1.5 0 0 1-1.5-1.5v-1h1"/><path d="M4.5 3.5a1 1 0 0 0-2 0v1h2M6.5 6h3M6.5 8.5h3"/>',
    "bell": '<path d="M4 11V7.5a4 4 0 0 1 8 0V11l1 1.5H3z"/><path d="M6.8 14a1.3 1.3 0 0 0 2.4 0"/>',
    "gem": '<path d="M4.5 3h7L14 6.5 8 13.5 2 6.5z"/><path d="M2 6.5h12M6 3l2 10.5L10 3"/>',
    "key": '<circle cx="5.5" cy="10.5" r="2.5"/><path d="M7.3 8.7 13 3M11 5l1.5 1.5M9.5 6.5 11 8"/>',
    "target": '<circle cx="8" cy="8" r="5.5"/><circle cx="8" cy="8" r="3"/><circle cx="8" cy="8" r=".8" fill="currentColor"/>',
    "candle": '<path d="M6 14V7h4v7M5 14h6"/><path d="M8 7V5.5M8 2.5c.8.8 1 1.5 1 2a1 1 0 0 1-2 0c0-.5.2-1.2 1-2z"/>',
    "pen": '<path d="M10.5 2.5l3 3-7.5 7.5-3.5.5.5-3.5z"/><path d="M9 4l3 3"/>',
    "play": '<path d="M5 3l8 5-8 5z" fill="currentColor" stroke="none"/>',
    "plus": '<path d="M8 3v10M3 8h10"/>',
    "search": '<circle cx="7" cy="7" r="4.5"/><path d="m10.5 10.5 3 3"/>',
    "sync": '<path d="M13 8a5 5 0 0 1-9 3M3 8a5 5 0 0 1 9-3"/><path d="M12 2v3h-3M4 14v-3h3"/>',
    "more": '<circle cx="3.5" cy="8" r="1" fill="currentColor"/><circle cx="8" cy="8" r="1" fill="currentColor"/>'
            '<circle cx="12.5" cy="8" r="1" fill="currentColor"/>',
    "edit": '<path d="M3 13l1-3 7-7 2 2-7 7z"/>',
    "place": '<path d="M8 14s4-4.2 4-7.5a4 4 0 0 0-8 0C4 9.8 8 14 8 14z"/><circle cx="8" cy="6.5" r="1.4"/>',
    "book": '<path d="M2.5 3.5h4a1.5 1.5 0 0 1 1.5 1.5v8a1.5 1.5 0 0 0-1.5-1.5h-4zM13.5 3.5h-4A1.5 1.5 0 0 0 8 5v8'
            'a1.5 1.5 0 0 1 1.5-1.5h4z"/>',
    "home": '<path d="M2.5 7.5 8 3l5.5 4.5M4 6.5V13h8V6.5"/>',
    "folder": '<path d="M2 4.5A1.5 1.5 0 0 1 3.5 3h3l1.5 1.5h4.5A1.5 1.5 0 0 1 14 6v5.5a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 2 11.5z"/>',
    "deck": '<rect x="3" y="2.5" width="10" height="11" rx="1.5"/><path d="M5.5 5.5h5M5.5 8h5M5.5 10.5h3"/>',
    "list": '<path d="M6 4h7.5M6 8h7.5M6 12h7.5"/><circle cx="3" cy="4" r=".8" fill="currentColor"/>'
            '<circle cx="3" cy="8" r=".8" fill="currentColor"/><circle cx="3" cy="12" r=".8" fill="currentColor"/>',
    "filter": '<path d="M2.5 3.5h11l-4.2 5v4l-2.6 1v-5z"/>',
    "check": '<rect x="2.5" y="2.5" width="11" height="11" rx="2"/><path d="m5.2 8.2 2 2 3.8-4.2"/>',
    "look": '<circle cx="8" cy="8" r="5.5"/><path d="M8 2.5v11" /><path d="M8 2.5a5.5 5.5 0 0 1 0 11z" fill="currentColor"/>',
    "calendar": '<rect x="2.5" y="3.5" width="11" height="10" rx="1.5"/><path d="M2.5 6.5h11M5.5 2v3M10.5 2v3"/>',
    "pause": '<path d="M6 4v8M10 4v8"/>',
    "question": '<circle cx="8" cy="8" r="5.5"/><path d="M6.4 6.3a1.7 1.7 0 1 1 2.4 1.6c-.6.3-.8.7-.8 1.3"/>'
                '<circle cx="8" cy="11.2" r=".6" fill="currentColor"/>',
    "repeat": '<path d="M3 7V6a2 2 0 0 1 2-2h7l-2-2M13 9v1a2 2 0 0 1-2 2H4l2 2"/>',
    "bolt": '<path d="M9 2 4 9h4l-1 5 5-7H8z"/>',
    "download": '<path d="M8 2.5v8M5 7.5l3 3 3-3M3 13h10"/>',
    "gear": '<circle cx="8" cy="8" r="2"/><path d="M8 2v2M8 12v2M2 8h2M12 8h2M3.8 3.8l1.4 1.4M10.8 10.8l1.4 1.4'
            'M3.8 12.2l1.4-1.4M10.8 5.2l1.4-1.4"/>',
    "spark": '<path d="M8 2.5 9.3 6.7 13.5 8 9.3 9.3 8 13.5 6.7 9.3 2.5 8 6.7 6.7z"/>',
    "sun": '<circle cx="8" cy="8" r="2.8"/><path d="M8 1.8v1.6M8 12.6v1.6M1.8 8h1.6M12.6 8h1.6M3.6 3.6l1.1 1.1'
           'M11.3 11.3l1.1 1.1M3.6 12.4l1.1-1.1M11.3 4.7l1.1-1.1"/>',
    "spread": '<path d="M2.5 5h7M2.5 11h7M8 3l2.5 2L8 7M8 9l2.5 2L8 13M13 3v10"/>',
    "info": '<circle cx="8" cy="8" r="5.5"/><path d="M8 7.2v3.6"/><circle cx="8" cy="5.2" r=".6" fill="currentColor"/>',
    "restore": '<path d="M3.5 8a4.5 4.5 0 1 0 1.3-3.2"/><path d="M3 2.5v3h3"/>',
    "import": '<path d="M8 2.5v7M5 6.5l3 3 3-3"/><path d="M2.5 10.5v2a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1v-2"/>',
    "close": '<path d="M4 4l8 8M12 4l-8 8"/>',
    "doc": '<path d="M4 2.5h5l3 3v8H4z"/><path d="M9 2.5v3h3M6 8.5h4M6 11h4"/>',
    "swap": '<path d="M3 5.5h9l-2.5-2.5M13 10.5H4l2.5 2.5"/>',
    "panel": '<rect x="2" y="3" width="12" height="10" rx="1.5"/><path d="M10 3v10"/>',  # (2.0.39) the sidebar, on the right (RTL)
    "tour": '<path d="M3 13.5V3l9 3.5L3 10"/>',
}

# the symbol that starts a menu label → its icon
MENU = {"⌂": "home", "📍": "place", "📚": "book", "📅": "calendar", "⏸": "pause", "❓": "question", "📝": "check",
        "🔁": "repeat", "🗂": "folder", "＋": "plus", "⚡": "bolt", "⤓": "download", "⚙": "gear", "🧠": "spark",
        "🏖": "sun", "⇉": "spread", "🧭": "tour", "ℹ": "info",
        "↺": "restore", "📂": "folder", "📥": "import", "✖": "close", "📄": "doc", "⇄": "swap"}


def svg(name: str, cls: str = "ic", color: str = "currentColor", size: int | None = None) -> str:
    dims = f' width="{size}" height="{size}"' if size else ""
    body = PATHS.get(name, "").replace("currentColor", color)
    return (f'<svg class="{cls}" viewBox="0 0 16 16"{dims} aria-hidden="true" fill="none" stroke="{color}" '
            f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" xmlns="http://www.w3.org/2000/svg">'
            f'{body}</svg>')


def qicon(name: str, color: str = "#1f3a5f", size: int = 32) -> Any:
    """A QIcon of the icon (None if it can't be drawn – then the label stays as it is)."""
    from aqt.qt import QIcon, QPixmap

    if name not in PATHS:
        return None
    pm = QPixmap()
    if not pm.loadFromData(svg(name, color=color, size=size).encode("utf-8"), "SVG"):
        return None
    return QIcon(pm)


def split_label(label: str) -> tuple[str | None, str]:
    """"📍  שיוך…" → ("place", "שיוך…"); a label without a known symbol stays as it is."""
    head, _sep, rest = label.partition(" ")
    name = MENU.get(head.strip())
    return (name, rest.strip()) if name and rest.strip() else (None, label)
