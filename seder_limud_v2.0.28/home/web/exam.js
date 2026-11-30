/* סדר לימוד 2 – the home screen: exams, practice and custom study (the form, the card in a
   box of its own, the keys). */
(function () {
  "use strict";
  var S = window.SL2;
  if (!S || S._exam) return;
  S._exam = true;
  var cmd = S.cmd, later = S.later, handlers = S.handlers, root = S.root;

  var EXPLAIN = { exam: "כל שאלה פעם אחת. מסמנים ידעתי / חצי / לא ידעתי, ובסוף מקבלים ציון. לא משנה את לוח החזרות.",
                  practice: "שאלה שלא ידעת חוזרת שוב בהמשך, עד שכל השאלות ידועות. לא משנה את לוח החזרות.",
                  study: "לימוד רגיל של אנקי על מה שבחרתם – והתשובות נספרות בלוח החזרות (חפיסה מסוננת)." };
  function examValues() {
    var box = document.getElementById("sl2-exam"); if (!box) return null;
    var o = { mode: box.dataset.mode || "exam", by: box.dataset.by || "deck" };
    box.querySelectorAll("[data-x]").forEach(function (f) {
      o[f.dataset.x] = f.type === "checkbox" ? f.checked : f.value;
    });
    var pl = document.getElementById("sl2-xplace");
    if (box.dataset.book && pl && pl.value === pl.defaultValue) { o.place = ""; o.book = box.dataset.book; o.key = box.dataset.key || ""; }
    return o;
  }
  function examCount() { var v = examValues(); if (v) { v.a = "exam-count"; cmd(v); } }
  handlers["exam-mode"] = function (el, d) {
    var box = document.getElementById("sl2-exam"); if (!box) return;
    box.dataset.mode = d.mode;
    box.querySelectorAll("[data-act=exam-mode]").forEach(function (b) { b.classList.toggle("on", b === el); });
    var ex = document.getElementById("sl2-xexplain"); if (ex) ex.textContent = EXPLAIN[d.mode];
  };
  handlers["exam-by"] = function (el, d) {
    var box = document.getElementById("sl2-exam"); if (!box) return;
    box.dataset.by = d.by;
    box.querySelectorAll("[data-act=exam-by]").forEach(function (b) { b.classList.toggle("on", b === el); });
    var f = box.querySelector('.byfield[data-by="' + d.by + '"] input, .byfield[data-by="' + d.by + '"] select');
    if (f && f.tagName === "INPUT") f.focus();
    examCount();
  };
  handlers["exam-start"] = function () { var v = examValues(); if (v) { v.a = "exam-start"; v.from_form = true; cmd(v); } };
  handlers["exam-move-in"] = function () {
    var sel = document.getElementById("sl2-xmove"); if (sel && sel.value) cmd({ a: "exam-move-in", id: sel.value });
  };
  document.addEventListener("input", function (e) {
    if (e.target.closest && e.target.closest("#sl2-exam [data-x]")) later("xcount", 300, examCount);
  });
  document.addEventListener("change", function (e) {
    if (e.target.closest && e.target.closest("#sl2-exam [data-x]")) later("xcount", 50, examCount);
  });
  /* arrows (exam_arrow_keys), the way the buttons sit on screen: ← ידעתי · ↓ חצי · → לא ידעתי; ↑ = the answer / next */
  var ARROWS = { ArrowLeft: "3", ArrowDown: "2", ArrowRight: "1", ArrowUp: " " };
  document.addEventListener("keydown", function (e) {
    var page = document.querySelector("#sl2 .exrun");
    if (!page || e.repeat || e.ctrlKey || e.altKey || e.metaKey) return;
    var t = e.target;
    if (t && (t.isContentEditable || /^(INPUT|SELECT|TEXTAREA)$/.test(t.tagName))) return;
    var k = e.key === "Enter" ? " " : e.key;
    if (ARROWS[k] && page.dataset.arrows === "1") {
      if (k !== "ArrowUp" && page.dataset.state !== "answer") return;  // grading only once the answer shows
      k = ARROWS[k];
    }
    var btn = page.querySelector('[data-key="' + k + '"]');
    var host = document.getElementById("sl2-excard");
    if (!btn && host && host.shadowRoot) btn = host.shadowRoot.querySelector('[data-key="' + k + '"]:not(.sl-dim):not(.sl-correct):not(.sl-wrong)');
    if (btn) { e.preventDefault(); btn.click(); }
  });

  /* the exam's clock (exam_timer): the start comes from Python, so it survives redrawing the page */
  function clock(ms) {
    var s = Math.max(0, Math.floor(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
    var two = function (n) { return (n < 10 ? "0" : "") + n; };
    return h ? h + ":" + two(m) + ":" + two(x) : m + ":" + two(x);
  }
  setInterval(function () {
    var t = document.querySelector("#sl2 .exrun .timer[data-start]");
    if (t) t.textContent = clock(Date.now() - (+t.dataset.start));
  }, 1000);

  S.onMain.push(function (m) { if (m.querySelector("#sl2-exam")) examCount(); });
  S.examForm = function () { examCount(); };
  S.examCard = function (body, css) {
    var host = document.getElementById("sl2-excard"); if (!host) return;
    var sh = host.shadowRoot;
    if (!sh) {
      sh = host.attachShadow({ mode: "open" });
      sh.addEventListener("click", function (e) {
        var o = e.target.closest && e.target.closest("[data-opt]");
        if (o && !o.classList.contains("sl-dim") && !o.classList.contains("sl-correct") && !o.classList.contains("sl-wrong")) {
          cmd({ a: "exam-mc", k: o.dataset.opt });
        }
      });
    }
    var night = document.body.classList.contains("nightMode") || document.body.classList.contains("night_mode") ||
      (root() && root().classList.contains("dark"));
    sh.innerHTML = "<style>" + css + "\n:host{display:block}.card{background:transparent !important;margin:0}" +
      "img{max-width:100%;height:auto}" + (night ? ".nightMode .card,.nightMode{color:#e6e3dc}" : "") + "</style><div class=\"" + (night ? "nightMode night_mode" : "") + "\">" + body + "</div>";
  };
})();
