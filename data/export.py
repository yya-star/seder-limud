"""Exporting questions to a Word (.docx) or PDF file: by decks (each deck a heading) or
by places in the books (each book and siman / daf a heading). The question in bold, the
answer under it.

The .docx is written directly (a zip of XML files – from "סדר לימוד" 1.x), the PDF with
Qt's own text document; nothing needs installing.
"""

from __future__ import annotations

import html as htmlmod
import re
import zipfile
from dataclasses import dataclass, field
from typing import Any

from ..core.qt import mw as _mw

_HEB = re.compile("[\u0590-\u05FF]")
_BAD_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f]")
LETTERS = ["א", "ב", "ג", "ד", "ה"]


@dataclass
class Item:
    q: list[str]
    options: list[str] = field(default_factory=list)
    a: list[str] = field(default_factory=list)
    at: str = ""  # a smaller place under the heading (סעיף…)


@dataclass
class Section:
    title: str
    level: int  # 1–3
    items: list[Item] = field(default_factory=list)


# ---------------------------------------------------------------- text (pure)


def html_to_paras(html: str) -> list[str]:
    if not html:
        return []
    h = re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", "", html)
    h = re.sub(r"(?is)<div[^>]*sl-src[^>]*>.*?</div>\s*</div>", "", h)
    h = re.sub(r"\[sound:[^\]]*\]|\[anki:[^\]]*\]", "", h)
    h = re.sub(r"(?i)<img[^>]*>", " [תמונה] ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(div|p|li|h[1-6]|tr|blockquote)>|<hr[^>]*>", "\n", h)
    h = re.sub(r"(?i)<li[^>]*>", "• ", h)
    h = re.sub(r"<[^>]+>", "", h)
    h = htmlmod.unescape(h).replace("\xa0", " ")
    return [re.sub(r"[ \t]+", " ", ln).strip() for ln in h.split("\n") if ln.strip()]


def card_item(card: Any) -> Item:
    """The question, the options (multiple choice) and the answer of a card, as lines."""
    from ..questions import notetypes as nt

    note = card.note()
    name = note.note_type()["name"]
    if name == nt.MC_NAME:
        correct = " ".join(html_to_paras(note[nt.F_CORRECT]))
        opts = [correct] + [" ".join(html_to_paras(note[f])) for f in nt.F_WRONG if note[f].strip()]
        order = sorted(range(len(opts)), key=lambda i: hash((note.id, i)) % 997)  # stable, not always first
        a = [f"✔ התשובה הנכונה: {correct}"]
        if note[nt.F_EXPL].strip():
            a.append("הסבר: " + " ".join(html_to_paras(note[nt.F_EXPL])))
        if note[nt.F_SRC].strip():
            a.append("מקור: " + " ".join(html_to_paras(note[nt.F_SRC])))
        return Item(html_to_paras(note[nt.F_Q]), [opts[i] for i in order], a)
    if name == nt.QA_NAME:
        a = html_to_paras(note[nt.QA_A])
        if note[nt.QA_NOTE].strip():
            a.append("הערה: " + " ".join(html_to_paras(note[nt.QA_NOTE])))
        if note[nt.QA_SRC].strip():
            a.append("מקור: " + " ".join(html_to_paras(note[nt.QA_SRC])))
        return Item(html_to_paras(note[nt.QA_Q]), [], a)
    q = html_to_paras(card.question())
    parts = re.split(r"(?i)<hr[^>]*id=.?answer.?[^>]*>", card.answer(), maxsplit=1)
    a = html_to_paras(parts[1]) if len(parts) == 2 else html_to_paras(card.answer())
    if len(parts) != 2 and a[: len(q)] == q:
        a = a[len(q):]
    return Item(q, [], a)


# ---------------------------------------------------------------- what goes in


def _cards(where: str, args: tuple, opts: dict) -> list[int]:
    susp = "" if opts.get("suspended") else " and c.queue != -1"
    rows = _mw().col.db.all(f"select c.id, c.nid from cards c join notes n on n.id = c.nid where {where}{susp} "
                            "order by n.id, c.ord", *args)
    seen: set[int] = set()
    out = []
    for cid, nid in rows:
        if opts.get("one_per_note", True) and nid in seen:
            continue
        seen.add(nid)
        out.append(cid)
    return out


def by_decks(deck_ids: list[int], opts: dict) -> list[Section]:
    col = _mw().col
    names = {d.id: d.name for d in col.decks.all_names_and_ids()}
    chosen = sorted((d for d in deck_ids if d in names), key=lambda d: [p.lower() for p in names[d].split("::")])
    out = []
    for did in chosen:
        name = names[did]
        items = []
        for cid in _cards("(c.did = ? or c.odid = ?)", (did, did), opts):
            try:
                it = card_item(col.get_card(cid))
            except Exception:
                continue
            if it.q:
                items.append(it)
        if not items and not col.decks.card_count(did, include_subdecks=True):
            continue
        depth = name.count("::")
        out.append(Section(name.split("::")[-1] if depth else name, min(depth + 1, 3), items))
    return out


def by_places(cids: list[int] | None, opts: dict) -> list[Section]:
    """Book › group (siman / daf / chapter) headings, in the tree's order; questions with no place at the end."""
    from ..places import store, tags

    col = _mw().col
    lib = store.library()
    order = {b["id"]: i for i, b in enumerate(lib.index)}
    if cids is None:
        cids = _cards("1", (), opts)
    rows = dict(col.db.all(f"select c.id, n.tags from cards c join notes n on n.id = c.nid "
                           f"where c.id in ({','.join(map(str, cids)) or '0'})"))
    groups: dict[tuple, list] = {}
    for cid in cids:
        pl = tags.first_place((rows.get(cid) or "").split())
        if pl and pl[0] in lib.books:
            book, key = pl
            g, gname = lib.group_of(book, key)
            d = lib.describe(book, key)
            b = lib.books[book]
            title = (("שו״ע " + b["he"]) if b.get("kind") == "shulchan_arukh" else b.get("full", b["he"])) + " · " + gname
            sort = (order.get(book, 9999), d[1] if d else (9999,))
            full = d[0] if d else ""
            at = full[len(gname):].strip() if full.startswith(gname) else ""
            gkey = (order.get(book, 9999), lib.describe(book, g)[1] if lib.describe(book, g) else (9999,), title)
        else:
            gkey, sort, at = (99999, (), "שאלות בלי מקום"), (), ""
        try:
            it = card_item(col.get_card(cid))
        except Exception:
            continue
        if it.q:
            it.at = at
            groups.setdefault(gkey, []).append((sort, it))
    out = []
    for gkey in sorted(groups, key=lambda k: (k[0], k[1])):
        items = [it for _s, it in sorted(groups[gkey], key=lambda x: x[0])]
        out.append(Section(gkey[2], 1, items))
    return out


# ---------------------------------------------------------------- Word


def _x(text: str) -> str:
    return htmlmod.escape(_BAD_XML.sub("", text), quote=False)


class Docx:
    def __init__(self, font: str = "David") -> None:
        self.font = font
        self.body: list[str] = []

    def para(self, text: str, style: str | None = None, bold: bool = False, before: int = 0,
             after: int = 0, keep_next: bool = False, color: str | None = None, size: int | None = None) -> None:
        ppr = ""
        if style:
            ppr += f'<w:pStyle w:val="{style}"/>'
        if keep_next:
            ppr += "<w:keepNext/>"
        ppr += "<w:bidi/>"
        ppr += f'<w:spacing w:before="{before}" w:after="{after}"/>'
        rpr = ""
        if bold:
            rpr += "<w:b/><w:bCs/>"
        if color:
            rpr += f'<w:color w:val="{color}"/>'
        if size:
            rpr += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        if _HEB.search(text):
            rpr += "<w:rtl/>"
        self.body.append(
            f'<w:p><w:pPr>{ppr}</w:pPr><w:r><w:rPr>{rpr}</w:rPr>'
            f'<w:t xml:space="preserve">{_x(text)}</w:t></w:r></w:p>'
        )

    def page_break(self) -> None:
        self.body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def save(self, path: str) -> None:
        f = _x(self.font)
        styles = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults>
 <w:rPrDefault><w:rPr><w:rFonts w:ascii="{f}" w:hAnsi="{f}" w:cs="{f}" w:eastAsia="{f}"/>
  <w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="he-IL" w:bidi="he-IL"/></w:rPr></w:rPrDefault>
 <w:pPrDefault><w:pPr><w:bidi/><w:spacing w:after="0" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault>
</w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>
<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:jc w:val="center"/><w:spacing w:after="240"/></w:pPr>
 <w:rPr><w:b/><w:bCs/><w:color w:val="1F3A5F"/><w:sz w:val="44"/><w:szCs w:val="44"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:spacing w:before="360" w:after="160"/><w:pBdr><w:bottom w:val="single" w:sz="8" w:space="4" w:color="A8834A"/></w:pBdr><w:outlineLvl w:val="0"/></w:pPr>
 <w:rPr><w:b/><w:bCs/><w:color w:val="1F3A5F"/><w:sz w:val="36"/><w:szCs w:val="36"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:spacing w:before="280" w:after="120"/><w:outlineLvl w:val="1"/></w:pPr>
 <w:rPr><w:b/><w:bCs/><w:color w:val="A8834A"/><w:sz w:val="30"/><w:szCs w:val="30"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:spacing w:before="220" w:after="100"/><w:outlineLvl w:val="2"/></w:pPr>
 <w:rPr><w:b/><w:bCs/><w:color w:val="44546A"/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr></w:style>
</w:styles>"""
        doc = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><w:body>'
            + "".join(self.body)
            + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1300" w:right="1300" w:bottom="1300" w:left="1300" w:header="708" w:footer="708" w:gutter="0"/>'
            "<w:bidi/></w:sectPr></w:body></w:document>"
        )
        ctypes = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""
        rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
        doc_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", ctypes)
            z.writestr("_rels/.rels", rels)
            z.writestr("word/document.xml", doc)
            z.writestr("word/styles.xml", styles)
            z.writestr("word/_rels/document.xml.rels", doc_rels)


def write_docx(path: str, title: str, subtitle: str, sections: list[Section], opts: dict) -> int:
    """→ how many questions were written."""
    doc = Docx(opts.get("font") or "David")
    if title:
        doc.para(title, style="Title")
    if subtitle:
        doc.para(subtitle, after=240, color="6B7380")
    count = 0
    first_top = True
    for sec in sections:
        if sec.level == 1 and opts.get("page_per_deck") and not first_top:
            doc.page_break()
        if sec.level == 1:
            first_top = False
        doc.para(sec.title, style=f"Heading{sec.level}")
        for n, it in enumerate(sec.items, start=1):
            count += 1
            prefix = f"{n}. " if opts.get("numbering") else ""
            for i, line in enumerate(it.q):
                text = (prefix if i == 0 else "") + line + (f"  ({it.at})" if i == 0 and it.at else "")
                doc.para(text, bold=True, before=200 if i == 0 else 0, keep_next=True)
            for i, txt in enumerate(it.options):
                doc.para(f"{LETTERS[i] if i < len(LETTERS) else '-'}. {txt}", keep_next=True)
            if opts.get("answers", True) and it.a:
                for i, line in enumerate(it.a):
                    doc.para(line, after=280 if i == len(it.a) - 1 else 0, color="333F4F")
            else:
                doc.para("", after=280)
    doc.save(path)
    return count


# ---------------------------------------------------------------- PDF


PDF_CSS = """
body { font-family: 'David', 'Frank Ruhl Libre', 'Times New Roman', serif; font-size: 12pt; color: #222; }
h1 { font-size: 20pt; color: #1f3a5f; text-align: center; }
.sub { text-align: center; color: #777; font-size: 10pt; }
h2 { font-size: 15pt; color: #1f3a5f; margin-top: 16pt; } h3 { font-size: 13pt; color: #a8834a; } h4 { font-size: 12pt; color: #44546a; }
.q { font-weight: bold; margin-top: 9pt; } .at { font-weight: normal; color: #888; font-size: 10pt; }
.o { margin-right: 14pt; } .a { color: #333f4f; margin-right: 14pt; margin-bottom: 6pt; }
"""


def build_html(title: str, subtitle: str, sections: list[Section], opts: dict) -> str:
    e = htmlmod.escape
    parts = [f'<html dir="rtl"><head><meta charset="utf-8"><style>{PDF_CSS}</style></head><body dir="rtl">']
    if title:
        parts.append(f'<h1 align="center">{e(title)}</h1>')
    if subtitle:
        parts.append(f'<p class="sub" align="center">{e(subtitle)}</p>')
    for sec in sections:
        parts.append(f'<h{sec.level + 1} dir="rtl" align="right" style="margin-top:18px">{e(sec.title)}</h{sec.level + 1}>')
        for n, it in enumerate(sec.items, start=1):
            num = f"{n}. " if opts.get("numbering") else ""
            at = f' <span class="at">({e(it.at)})</span>' if it.at else ""
            parts.append(f'<p class="q" dir="rtl" align="right" style="margin-top:14px; margin-bottom:2px; font-weight:bold">'
                         f'{num}{"<br>".join(e(x) for x in it.q)}{at}</p>')
            for i, o in enumerate(it.options):
                parts.append(f'<p class="o" dir="rtl" align="right" style="margin:0 18px 0 0">'
                             f'{LETTERS[i] if i < len(LETTERS) else "-"}. {e(o)}</p>')
            if opts.get("answers", True) and it.a:
                parts.append(f'<p class="a" dir="rtl" align="right" style="margin:2px 18px 8px 0; color:#333f4f">'
                             f'{"<br>".join(e(x) for x in it.a)}</p>')
    parts.append("</body></html>")
    return "".join(parts)


def write_pdf(path: str, title: str, subtitle: str, sections: list[Section], opts: dict) -> int:
    from aqt.qt import QMarginsF, QPageLayout, QPageSize, QPdfWriter, QTextDocument

    writer = QPdfWriter(path)
    writer.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                     QMarginsF(18, 18, 18, 18), QPageLayout.Unit.Millimeter))
    writer.setResolution(300)
    doc = QTextDocument()
    doc.documentLayout().setPaintDevice(writer)  # font sizes in points of the PDF, not of the screen
    doc.setHtml(build_html(title, subtitle, sections, opts))
    rect = writer.pageLayout().paintRectPixels(writer.resolution())
    doc.setPageSize(rect.size().toSizeF())
    printer = getattr(doc, "print", None) or getattr(doc, "print_")
    printer(writer)
    return sum(len(s.items) for s in sections)
