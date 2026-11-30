"""A card's HTML shown inside the add-on's own pages (pure).

The home page can send commands to the add-on (pycmd "sl2:…"), so what comes from a field – maybe of a shared
deck someone else made – must not run code there, press the page's buttons or restyle the page:

    clean(html)    the HTML for showing: no scripts / styles / frames / forms, no on… handlers, no
                   javascript: links, none of the page's own data-act / data-cmd / sl2… ids
    unsafe(html)   True if clean() would take something away – such a field is not edited in place (saving
                   what is shown would delete it from the note); it is edited in Anki's editor
"""

from __future__ import annotations

import html as _html
import re
from html.parser import HTMLParser

# removed with everything inside them
_DROP = {"script", "style", "iframe", "frame", "frameset", "object", "applet", "noscript", "title", "select",
         "textarea", "template"}
# the tag removed, what is inside it kept (or it has nothing inside)
_UNWRAP = {"embed", "link", "meta", "base", "form", "input", "button", "html", "head", "body"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "param"}
_URLS = {"href", "src", "xlink:href", "action", "formaction", "data", "poster", "background"}


def _bad_url(value: str) -> bool:
    v = re.sub(r"[\x00-\x20]+", "", value or "").lower()
    return v.startswith(("javascript:", "vbscript:", "data:text/html", "data:image/svg", "pycmd:"))


def _bad_attr(name: str, value: str) -> bool:
    if name.startswith("on") or name in ("data-act", "data-cmd", "srcdoc", "contenteditable"):
        return True
    if name == "id" and value.lower().startswith(("sl2", "slr")):
        return True
    return name in _URLS and _bad_url(value)


class _Cleaner(HTMLParser):
    def __init__(self, keep_style: bool = False) -> None:
        super().__init__(convert_charrefs=False)
        self.drop = _DROP - {"style"} if keep_style else _DROP
        self.out: list[str] = []
        self.dropping: list[str] = []
        self.removed = False

    def _tag(self, tag: str, attrs: list, closed: bool) -> None:
        if tag in self.drop:
            self.removed = True
            if not closed:
                self.dropping.append(tag)
            return
        if self.dropping:
            return
        if tag in _UNWRAP:
            self.removed = True
            return
        parts = [tag]
        for name, value in attrs:
            if _bad_attr(name, value or ""):
                self.removed = True
                continue
            if not re.match(r"^[^\s\"'<>/=]+$", name):
                self.removed = True
                continue
            parts.append(name if value is None else f'{name}="{_html.escape(value, quote=True)}"')
        self.out.append("<" + " ".join(parts) + ">")
        if closed and tag not in _VOID:
            self.out.append(f"</{tag}>")

    def handle_starttag(self, tag: str, attrs: list) -> None:
        self._tag(tag, attrs, False)

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        self._tag(tag, attrs, True)

    def handle_endtag(self, tag: str) -> None:
        if self.dropping:
            if tag == self.dropping[-1]:
                self.dropping.pop()
            return
        if tag not in self.drop and tag not in _UNWRAP and tag not in _VOID:
            self.out.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if not self.dropping:
            # a "<" the parser left as text must stay text
            self.out.append(data.replace("<", "&lt;"))

    def handle_entityref(self, name: str) -> None:
        if not self.dropping:
            self.out.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        if not self.dropping:
            self.out.append(f"&#{name};")


def _run(text: str, keep_style: bool = False) -> tuple[str, bool]:
    p = _Cleaner(keep_style)
    try:
        p.feed(text or "")
        p.close()
    except Exception:  # unreadable HTML: show it as text
        return _html.escape(text or ""), True
    return "".join(p.out), p.removed


def clean(text: str, keep_style: bool = False) -> str:
    """keep_style: <style> stays – for a card shown in its own box (an exam's shadow root)."""
    return _run(text, keep_style)[0]


def unsafe(text: str) -> bool:
    return _run(text)[1]
