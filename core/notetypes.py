"""The add-on's note types: multiple choice (the correct answer has its own
field, options are shuffled each time), question & answer, question with
hints, and fill-in (cloze). Also making editor fields right-to-left."""

from __future__ import annotations

import re

from aqt import mw


MC_NAME = "רב ברירה (סדר לימוד)"


MC_VERSION = 6


MARKER = "<!-- seder-limud-mc v%d -->"


F_Q = "שאלה"


F_CORRECT = "תשובה נכונה"


F_WRONG = ["מסיח 1", "מסיח 2", "מסיח 3", "מסיח 4"]


F_EXPL = "הסבר"


F_SRC = "מקור"


FIELDS = [F_Q, F_CORRECT, *F_WRONG, F_EXPL, F_SRC]


def _src_block() -> str:
    parts = [f'<div data-k="0">{{{{{F_CORRECT}}}}}</div>']
    for i, f in enumerate(F_WRONG, start=1):
        parts.append(f'<div data-k="{i}">{{{{{f}}}}}</div>')
    return '<div class="sl-src" style="display:none">' + "".join(parts) + "</div>"


SCRIPT = r"""
<script>
(function(){
  var roots = document.querySelectorAll('.sl-mc');
  var root = roots[roots.length-1]; if(!root) return;
  var side = root.getAttribute('data-side');
  var src = root.querySelectorAll('.sl-src > div');
  var opts = [];
  for (var i=0;i<src.length;i++){
    var h = src[i].innerHTML.replace(/^\s+|\s+$/g,'');
    if (h) opts.push({k: +src[i].getAttribute('data-k'), h: h});
  }
  function hash(s){var h=0;for(var i=0;i<s.length;i++){h=((h<<5)-h+s.charCodeAt(i))|0;}return (h>>>0).toString(36);}
  var qel = root.querySelector('.sl-q');
  var key = 'slmc_' + hash((qel?qel.textContent:'') + '|' + (opts.length?opts[0].h:''));
  window.__slmc = window.__slmc || {};
  function store(k,v){ try{sessionStorage.setItem(k,v);}catch(e){} window.__slmc[k]=v; }
  function load(k){ var v=null; try{v=sessionStorage.getItem(k);}catch(e){}
    if (v===null && (k in window.__slmc)) v = window.__slmc[k]; return v; }

  var order = null;
  if (side==='back'){
    var o = load(key+'_o');
    if (o){ order = o.split(',').map(Number); if (order.length!==opts.length) order=null; }
  }
  if (!order){
    order=[]; for (var i=0;i<opts.length;i++) order.push(i);
    for (var i=order.length-1;i>0;i--){ var j=Math.floor(Math.random()*(i+1)); var t=order[i]; order[i]=order[j]; order[j]=t; }
    if (side==='front'){ store(key+'_o', order.join(',')); store(key+'_c',''); }
  }
  var letters = ['א','ב','ג','ד','ה'];
  var chosen = side==='back' ? load(key+'_c') : null;
  var hasChoice = chosen!==null && chosen!=='';
  var box = root.querySelector('.sl-opts'); box.innerHTML='';
  var buttons=[];
  order.forEach(function(oi,pos){
    var b=document.createElement('div'); b.className='sl-opt';
    b.innerHTML='<span class="sl-letter">'+letters[pos]+'</span><span class="sl-txt">'+opts[oi].h+'</span>';
    if (side==='front'){ b.onclick=function(){ pick(pos); }; }
    else {
      if (opts[oi].k===0) b.className+=' sl-correct';
      else if (hasChoice && +chosen===oi) b.className+=' sl-wrong';
      else b.className+=' sl-dim';
      if (hasChoice && +chosen===oi) b.className+=' sl-chosen';
    }
    box.appendChild(b); buttons.push(b);
  });
  var done=false;
  function reveal(){
    if (typeof pycmd!=='undefined'){ pycmd('ans'); }
    else if (typeof showAnswer==='function'){ showAnswer(); }
    else if (window.AnkiDroidJS && AnkiDroidJS.ankiShowAnswer){ AnkiDroidJS.ankiShowAnswer(); }
  }
  function pick(pos){
    if (done) return; var oi=order[pos]; if (oi===undefined) return;
    done=true; store(key+'_c', String(oi));
    buttons.forEach(function(x){x.classList.remove('sl-chosen');});
    buttons[pos].classList.add('sl-chosen');
    setTimeout(reveal, 200);
  }
  window.slmcPick = function(n){ if (side==='front') pick(n); };
  if (side==='back'){
    window.slmcPick = function(){};
    var res = root.querySelector('.sl-result');
    var correctH = ''; for (var i=0;i<opts.length;i++){ if (opts[i].k===0) correctH = opts[i].h; }
    function txt(h){ var d=document.createElement('div'); d.innerHTML=h; return (d.textContent||'').replace(/\s+/g,' ').trim(); }
    // marks on the options themselves, so it is clear even without colors
    buttons.forEach(function(b){
      if (b.classList.contains('sl-correct')) b.insertAdjacentHTML('beforeend','<span class="sl-mark ok">✔</span>');
      else if (b.classList.contains('sl-wrong')) b.insertAdjacentHTML('beforeend','<span class="sl-mark bad">✘</span>');
    });
    window.slmcCorrectText = txt(correctH);
    if (hasChoice){
      var ok = opts[+chosen] && opts[+chosen].k===0;
      window.slmcChosen = opts[+chosen] ? txt(opts[+chosen].h) : '';
      res.className='sl-result '+(ok?'ok':'bad');
      if (ok) {
        res.innerHTML = '<div class="sl-r1">✔ תשובה נכונה</div>';
      } else {
        res.innerHTML = '<div class="sl-r1">✘ תשובה שגויה</div>' +
          '<div class="sl-r2"><span class="sl-tag bad">בחרת</span>' + opts[+chosen].h + '</div>' +
          '<div class="sl-r2"><span class="sl-tag ok">התשובה הנכונה</span>' + correctH + '</div>';
      }
      window.slmcResult = ok ? '1' : '0';
      if (typeof pycmd!=='undefined'){ try{ pycmd('sl:mc:'+(ok?1:0)); }catch(e){} }
    } else {
      window.slmcChosen = '';
      res.className='sl-result none';
      res.innerHTML = '<div class="sl-r1">לא נבחרה תשובה</div>' +
        '<div class="sl-r2"><span class="sl-tag ok">התשובה הנכונה</span>' + correctH + '</div>';
      window.slmcResult = 'none';
      if (typeof pycmd!=='undefined'){ try{ pycmd('sl:mc:none'); }catch(e){} }
    }
  }
})();
</script>
"""


FRONT = (
    MARKER % MC_VERSION
    + f"""
<div class="sl-mc" data-side="front">
  <div class="sl-q">{{{{{F_Q}}}}}</div>
  <div class="sl-opts"></div>
  <div class="sl-hint">בחרו את התשובה הנכונה</div>
  {_src_block()}
</div>
"""
    + SCRIPT
)


BACK = (
    MARKER % MC_VERSION
    + f"""
<div class="sl-mc" data-side="back">
  <div class="sl-q">{{{{{F_Q}}}}}</div>
  <div class="sl-result"></div>
  <div class="sl-opts"></div>
  {{{{#{F_EXPL}}}}}<div class="sl-expl"><span class="sl-lbl">הסבר</span>{{{{{F_EXPL}}}}}</div>{{{{/{F_EXPL}}}}}
  {{{{#{F_SRC}}}}}<div class="sl-source">מקור: {{{{{F_SRC}}}}}</div>{{{{/{F_SRC}}}}}
  {_src_block()}
</div>
"""
    + SCRIPT
)


CSS = """
.card {
  font-family: "Segoe UI", "Assistant", "Heebo", "Arial", sans-serif;
  font-size: 22px;
  color: #1e2836;
  background-color: #ffffff;
  direction: rtl;
  text-align: right;
}
.nightMode.card, .night_mode .card { color: #e7e9ec; background-color: #1d2026; }
.sl-mc { max-width: 760px; margin: 0 auto; }
.sl-q { font-size: 1.12em; font-weight: 600; line-height: 1.55; margin-bottom: 18px; }
.sl-opts { display: flex; flex-direction: column; gap: 9px; }
.sl-opt {
  display: flex; align-items: center; gap: 14px;
  padding: 11px 16px; border-radius: 14px;
  border: 1.5px solid var(--sl-border, #e3ddd2); background: var(--sl-surface2, #faf8f4);
  cursor: pointer; line-height: 1.45; transition: all .12s ease; font-size: .95em;
}
.sl-opt:hover { border-color: var(--sl-gold, #a8834a); background: var(--sl-hover, #f4efe5); }
.sl-letter {
  flex: 0 0 auto; width: 30px; height: 30px; border-radius: 50%;
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--sl-accent-soft, #e6ecf4); color: var(--sl-accent, #1f3a5f); font-weight: 700; font-size: .8em;
}
.sl-chosen { border-color: var(--sl-accent, #1f3a5f); box-shadow: 0 0 0 2px var(--sl-accent-soft, #1f3a5f33); }
.sl-correct { border-color: var(--sl-good, #15803d); background: rgba(21,128,61,.10); cursor: default; }
.sl-correct .sl-letter { background: var(--sl-good, #15803d); color: #fff; }
.sl-wrong { border-color: var(--sl-danger, #b91c1c); background: rgba(185,28,28,.09); cursor: default; }
.sl-wrong .sl-letter { background: var(--sl-danger, #b91c1c); color: #fff; }
.sl-dim { opacity: .55; cursor: default; }
.sl-dim:hover { border-color: var(--sl-border, #e3ddd2); background: var(--sl-surface2, #faf8f4); }
.sl-hint { margin-top: 12px; font-size: .68em; color: var(--sl-muted, #8a8f98); text-align: center; }
.sl-mc { text-align: right; direction: rtl; }
.sl-result { margin: 0 0 14px; font-size: .92em; }
.sl-r1 { font-weight: 700; margin-bottom: 6px; }
.sl-r2 { display: flex; align-items: baseline; gap: 10px; margin: 4px 0; line-height: 1.5; color: var(--sl-text, #1e2836); font-weight: 500; }
.sl-tag { flex: 0 0 auto; font-size: .72em; font-weight: 700; padding: 2px 9px; border-radius: 999px; }
.sl-tag.ok { background: rgba(21,128,61,.14); color: var(--sl-good, #15803d); }
.sl-tag.bad { background: rgba(185,28,28,.12); color: var(--sl-danger, #b91c1c); }
.sl-mark { margin-inline-start: auto; font-weight: 800; font-size: .95em; }
.sl-mark.ok { color: var(--sl-good, #15803d); }
.sl-mark.bad { color: var(--sl-danger, #b91c1c); }
.sl-result.ok { color: var(--sl-good, #15803d); }
.sl-result.bad { color: var(--sl-danger, #b91c1c); }
.sl-result.none { color: var(--sl-muted, #8a8f98); }
.sl-expl {
  margin-top: 16px; padding: 12px 16px; border-radius: 12px; line-height: 1.55; font-size: .9em;
  background: var(--sl-surface2, #f6f1e7); border-right: 4px solid var(--sl-gold, #a8834a);
}
.sl-lbl { display: block; font-weight: 700; color: var(--sl-gold, #a8834a); margin-bottom: 4px; font-size: .85em; }
.sl-source { margin-top: 8px; color: var(--sl-muted, #8a8f98); font-size: .75em; }
.nightMode .sl-opt { background: var(--sl-surface2, #252932); border-color: var(--sl-border, #343a45); }
.nightMode .sl-letter { background: var(--sl-accent-soft, #243246); color: var(--sl-accent, #8db4e6); }
.nightMode .sl-expl { background: var(--sl-surface2, #2a2620); }
"""


def _ensure(name: str, fields: list[str], tmpl_name: str, front: str, back: str, css: str,
            marker: str, version: int, cloze: bool = False) -> dict | None:
    """Create a note type if missing; update its templates when the add-on ships
    a newer version (only if the user kept the version marker)."""
    if not mw or not mw.col:
        return None
    mm = mw.col.models
    m = mm.by_name(name)
    if m is None:
        m = mm.new(name)
        if cloze:
            from anki.consts import MODEL_CLOZE

            m["type"] = MODEL_CLOZE
        for f in fields:
            fld = mm.new_field(f)
            fld["rtl"] = True
            mm.add_field(m, fld)
        t = mm.new_template(tmpl_name)
        t["qfmt"] = front
        t["afmt"] = back
        mm.add_template(m, t)
        m["css"] = css
        m["sortf"] = 0
        mm.add(m)
        return mm.by_name(name)
    qfmt = m["tmpls"][0].get("qfmt", "")
    for v in range(1, version):
        if (marker % v) in qfmt:
            names = [f["name"] for f in m["flds"]]
            if all(f in names for f in fields):
                m["tmpls"][0]["qfmt"] = front
                m["tmpls"][0]["afmt"] = back
                m["css"] = css
                mm.update_dict(m)
            break
    return m


def ensure_model() -> dict | None:
    return _ensure(MC_NAME, FIELDS, "רב ברירה", FRONT, BACK, CSS, MARKER, MC_VERSION)


QA_NAME = "שאלה ותשובה (סדר לימוד)"


QA_VERSION = 1


QA_MARKER = "<!-- seder-limud-qa v%d -->"


QA_Q, QA_A, QA_NOTE, QA_SRC = "שאלה", "תשובה", "הערה", "מקור"


QA_FIELDS = [QA_Q, QA_A, QA_NOTE, QA_SRC]


QA_FRONT = (QA_MARKER % QA_VERSION) + f"""
<div class="sl-qa">
  <div class="sl-qa-q">{{{{{QA_Q}}}}}</div>
</div>
"""


QA_BACK = (QA_MARKER % QA_VERSION) + f"""
<div class="sl-qa">
  <div class="sl-qa-q">{{{{{QA_Q}}}}}</div>
  <div class="sl-orn"><span>◆</span></div>
  <div class="sl-qa-a">{{{{{QA_A}}}}}</div>
  {{{{#{QA_NOTE}}}}}<div class="sl-qa-note"><span class="sl-lbl">הערה</span>{{{{{QA_NOTE}}}}}</div>{{{{/{QA_NOTE}}}}}
  {{{{#{QA_SRC}}}}}<div class="sl-qa-src">מקור: {{{{{QA_SRC}}}}}</div>{{{{/{QA_SRC}}}}}
</div>
"""


QA_CSS = """
.card {
  font-family: "Segoe UI", "Assistant", "Heebo", "Arial", sans-serif;
  font-size: 23px; color: #1e2836; background-color: #ffffff;
  direction: rtl; text-align: center;
}
.nightMode.card, .night_mode .card { color: #e7e9ec; background-color: #1d2026; }
.sl-qa { max-width: 780px; margin: 0 auto; line-height: 1.7; }
.sl-qa-q { font-size: 1.15em; font-weight: 600; color: var(--sl-text, #1e2836); padding: 4px 0; }
.sl-orn { display: flex; align-items: center; gap: 12px; margin: 20px 6%; color: var(--sl-gold, #a8834a); font-size: 11px; }
.sl-orn::before, .sl-orn::after { content: ""; flex: 1; height: 1px;
  background: linear-gradient(to left, transparent, var(--sl-gold, #a8834a)); }
.sl-orn::after { background: linear-gradient(to right, transparent, var(--sl-gold, #a8834a)); }
.sl-qa-a {
  text-align: right; background: var(--sl-surface2, #faf8f4); border-radius: 14px;
  padding: 14px 20px; border-right: 4px solid var(--sl-gold, #a8834a);
}
.sl-qa-note { text-align: right; margin-top: 12px; font-size: .85em; color: var(--sl-muted, #6b7380); }
.sl-lbl { display: block; font-weight: 700; color: var(--sl-gold, #a8834a); font-size: .8em; }
.sl-qa-src { margin-top: 10px; font-size: .7em; color: var(--sl-muted, #8a8f98); }
.sl-qa b, .sl-qa strong { color: var(--sl-accent, #1f3a5f); }
.nightMode .sl-qa-a { background: var(--sl-surface2, #252932); }
"""


def ensure_qa_model() -> dict | None:
    return _ensure(QA_NAME, QA_FIELDS, "שאלה ותשובה", QA_FRONT, QA_BACK, QA_CSS, QA_MARKER, QA_VERSION)


HINT_NAME = "שאלה עם רמז (סדר לימוד)"


HINT_VERSION = 1


HINT_MARKER = "<!-- seder-limud-hint v%d -->"


H_Q, H_HINT, H_HINT2, H_A, H_SRC = "שאלה", "רמז", "רמז נוסף", "תשובה", "מקור"


HINT_FIELDS = [H_Q, H_HINT, H_HINT2, H_A, H_SRC]


HINT_FRONT = (HINT_MARKER % HINT_VERSION) + f"""
<div class="sl-qa">
  <div class="sl-qa-q">{{{{{H_Q}}}}}</div>
  <div class="sl-hints">
    {{{{#{H_HINT}}}}}<div class="sl-hint-box">{{{{hint:{H_HINT}}}}}</div>{{{{/{H_HINT}}}}}
    {{{{#{H_HINT2}}}}}<div class="sl-hint-box">{{{{hint:{H_HINT2}}}}}</div>{{{{/{H_HINT2}}}}}
  </div>
</div>
"""


HINT_BACK = (HINT_MARKER % HINT_VERSION) + f"""
<div class="sl-qa">
  <div class="sl-qa-q">{{{{{H_Q}}}}}</div>
  {{{{#{H_HINT}}}}}<div class="sl-hint-shown"><span>💡 רמז</span>{{{{{H_HINT}}}}}</div>{{{{/{H_HINT}}}}}
  {{{{#{H_HINT2}}}}}<div class="sl-hint-shown"><span>💡 רמז נוסף</span>{{{{{H_HINT2}}}}}</div>{{{{/{H_HINT2}}}}}
  <div class="sl-orn"><span>◆</span></div>
  <div class="sl-qa-a">{{{{{H_A}}}}}</div>
  {{{{#{H_SRC}}}}}<div class="sl-qa-src">מקור: {{{{{H_SRC}}}}}</div>{{{{/{H_SRC}}}}}
</div>
"""


HINT_CSS = QA_CSS + """
.sl-hints { margin-top: 18px; display: flex; flex-direction: column; align-items: center; gap: 8px; }
.sl-hint-box a.hint {
  display: inline-block; text-decoration: none; font-size: .72em; font-weight: 700;
  color: var(--sl-gold, #a8834a); border: 1.5px dashed var(--sl-gold, #a8834a);
  border-radius: 999px; padding: 4px 16px;
}
.sl-hint-box a.hint::before { content: "💡 "; }
.sl-hint-box a.hint:hover { background: var(--sl-surface2, #faf8f4); }
.sl-hint-box div.hint {
  margin-top: 6px; font-size: .85em; color: var(--sl-muted, #6b7380);
  background: var(--sl-surface2, #faf8f4); border-radius: 10px; padding: 8px 14px;
}
.sl-hint-shown { margin: 8px auto 0; max-width: 90%; font-size: .78em; color: var(--sl-muted, #6b7380); }
.sl-hint-shown span { font-weight: 700; color: var(--sl-gold, #a8834a); margin-left: 8px; }
"""


def ensure_hint_model() -> dict | None:
    return _ensure(HINT_NAME, HINT_FIELDS, "שאלה עם רמז", HINT_FRONT, HINT_BACK, HINT_CSS,
                   HINT_MARKER, HINT_VERSION)


CLOZE_NAME = "השלמה (סדר לימוד)"


CLOZE_VERSION = 1


CLOZE_MARKER = "<!-- seder-limud-cloze v%d -->"


C_TEXT, C_NOTE, C_SRC = "טקסט", "הערה", "מקור"


CLOZE_FIELDS = [C_TEXT, C_NOTE, C_SRC]


CLOZE_FRONT = (CLOZE_MARKER % CLOZE_VERSION) + f"""
<div class="sl-qa"><div class="sl-cloze-text">{{{{cloze:{C_TEXT}}}}}</div></div>
"""


CLOZE_BACK = (CLOZE_MARKER % CLOZE_VERSION) + f"""
<div class="sl-qa"><div class="sl-cloze-text">{{{{cloze:{C_TEXT}}}}}</div>
  {{{{#{C_NOTE}}}}}<div class="sl-qa-note"><span class="sl-lbl">הערה</span>{{{{{C_NOTE}}}}}</div>{{{{/{C_NOTE}}}}}
  {{{{#{C_SRC}}}}}<div class="sl-qa-src">מקור: {{{{{C_SRC}}}}}</div>{{{{/{C_SRC}}}}}
</div>
"""


CLOZE_CSS = QA_CSS + """
.sl-cloze-text { font-size: 1.08em; line-height: 1.9; }
.cloze { font-weight: 700; color: var(--sl-accent, #1f3a5f);
  border-bottom: 2px solid var(--sl-gold, #a8834a); padding: 0 4px; }
"""


def ensure_cloze_model() -> dict | None:
    return _ensure(CLOZE_NAME, CLOZE_FIELDS, "השלמה", CLOZE_FRONT, CLOZE_BACK, CLOZE_CSS,
                   CLOZE_MARKER, CLOZE_VERSION, cloze=True)


_HEB = re.compile("[\u0590-\u05FF]")


# ---------------------------------------------------------------- for the add form

def addon_types() -> list[tuple[str, str, object]]:
    """(key, name, ensure function) of the add-on's own question types."""
    return [("qa", QA_NAME, ensure_qa_model), ("mc", MC_NAME, ensure_model),
            ("hint", HINT_NAME, ensure_hint_model), ("cloze", CLOZE_NAME, ensure_cloze_model)]


# fields shown at once in the add form (the rest open with "+"); others: the first two
OPEN_FIELDS = {
    MC_NAME: {F_Q, F_CORRECT, F_WRONG[0], F_WRONG[1]},
    HINT_NAME: {H_Q, H_HINT, H_A},
    CLOZE_NAME: {C_TEXT},
}


def open_fields(model: dict) -> set[int]:
    names = OPEN_FIELDS.get(model["name"])
    if not names:
        return {0, 1}
    return {i for i, f in enumerate(model["flds"]) if f["name"] in names}
