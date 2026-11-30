/* סדר לימוד 2 – the home screen: adding a question (as a card), and adding many at once. */
(function () {
  "use strict";
  var S = window.SL2;
  if (!S || S._add) return;
  S._add = true;
  var cmd = S.cmd, later = S.later, handlers = S.handlers;

  function addFields() {
    return Array.prototype.map.call(document.querySelectorAll("#sl2 [data-add]"), function (f) { return f.innerHTML; });
  }
  function clearAdd(keepPlace) {
    document.querySelectorAll("#sl2 [data-add]").forEach(function (f) { f.innerHTML = ""; });
    document.querySelectorAll("#sl2 .extra").forEach(function (x) { x.hidden = true; });
    document.querySelectorAll("#sl2 [data-act=show-extra]").forEach(function (x) { x.hidden = false; });
    var p = document.getElementById("sl2-place");
    if (p && !keepPlace) { p.value = ""; S.placeResult("", false); }
    var first = document.querySelector("#sl2 [data-add]"); if (first) first.focus();
  }
  function saveAdd() {
    var deck = document.getElementById("sl2-deck"), type = document.getElementById("sl2-type");
    var place = document.getElementById("sl2-place"), keep = document.getElementById("sl2-keep");
    var byPlace = document.getElementById("sl2-bydeck");
    cmd({ a: "add-save", deck: deck && deck.value, type: type && type.value, place: place ? place.value : "",
          keep: !!(keep && keep.checked), bydeck: !!(byPlace && byPlace.checked), fields: addFields() });
  }
  handlers["show-extra"] = function (el, d) {
    var box = document.getElementById("sl2-extra-" + d.i);
    if (box) { box.hidden = false; el.hidden = true; var f = box.querySelector("[data-add]"); if (f) f.focus(); }
  };
  handlers["add-save"] = function () { saveAdd(); };
  /* 📜: the source (מקורות מאוצריא) of the place written, with the question so far (to find the exact passage) */
  handlers["add-source"] = function () {
    var type = document.getElementById("sl2-type"), place = document.getElementById("sl2-place");
    cmd({ a: "add-source", type: type && type.value, place: place ? place.value : "", fields: addFields() });
  };
  handlers["add-clear"] = function () { clearAdd(false); };

  /* the key that adds (Ctrl+Enter always; Shift+Enter or Enter by the setting) */
  document.addEventListener("keydown", function (e) {
    var ap = document.querySelector("#sl2 .addpage");
    if (!ap || e.key !== "Enter" || e.altKey) return;
    var mode = ap.dataset.savekey || "ctrl_enter", ctrl = e.ctrlKey || e.metaKey;
    var hit = ctrl || (mode === "shift_enter" && e.shiftKey) || (mode === "enter" && !e.shiftKey);
    var inField = e.target && e.target.closest && e.target.closest("[data-add]");
    if (hit && (inField || ctrl || mode !== "enter" || e.target === document.body)) { e.preventDefault(); saveAdd(); }
  });

  /* adding many at once */
  function quickValues() {
    var g = function (id) { var el = document.getElementById(id); return el ? (el.type === "checkbox" ? el.checked : el.value) : ""; };
    var rows = document.querySelectorAll("#sl2-qprev input[data-row]");
    var keep = rows.length ? Array.prototype.filter.call(rows, function (r) { return r.checked; })
      .map(function (r) { return r.dataset.row; }) : null;
    return { text: g("sl2-qtext"), sep: g("sl2-qsep"), deck: g("sl2-qdeck"), place: g("sl2-qplace"), tags: g("sl2-qtags"),
             exam: !!g("sl2-qexam"), type: g("sl2-qtype"), keep_rows: keep };
  }
  function quickPreview() { var v = quickValues(); cmd({ a: "quick-preview", text: v.text, sep: v.sep }); }
  /* a cell of the table was changed: the text follows (Enter or leaving the cell) */
  function quickCommit(el) {
    var v = quickValues();
    if (el.textContent.trim() === el.dataset.orig) return;
    cmd({ a: "quick-edit", text: v.text, sep: v.sep, row: el.dataset.row, field: el.dataset.f, value: el.textContent });
  }
  document.addEventListener("focusout", function (e) {
    var el = e.target.closest && e.target.closest("#sl2-qprev .ed"); if (el) quickCommit(el);
  });
  document.addEventListener("keydown", function (e) {
    var el = e.target.closest && e.target.closest("#sl2-qprev .ed");
    if (el && e.key === "Enter" && !e.ctrlKey) { e.preventDefault(); el.blur(); }
  });
  handlers["quick-del"] = function (t) {
    var v = quickValues();
    cmd({ a: "quick-edit", text: v.text, sep: v.sep, row: t.dataset.row, field: "del", value: "" });
  };
  handlers["quick-file"] = function () { var v = quickValues(); cmd({ a: "quick-file", text: v.text, sep: v.sep }); };
  document.addEventListener("change", function (e) {  // a row's box: its line fades when left out
    var r = e.target.closest && e.target.closest("#sl2-qprev input[data-row]");
    if (r) r.closest("tr").classList.toggle("off", !r.checked);
  });
  handlers["quick-add"] = function () { var v = quickValues(); v.a = "quick-add"; cmd(v); };

  /* typing: the place is read as you type; the list's preview follows the text */
  document.addEventListener("input", function (e) {
    if (e.target.id === "sl2-qtext") { later("quick", 300, quickPreview); return; }
    if (e.target.id === "sl2-place" || e.target.id === "sl2-qplace") {
      later("place", 250, function () { cmd({ a: "resolve", text: e.target.value }); });
    }
  });

  /* the check boxes are remembered at once; changing the type redraws the form */
  document.addEventListener("change", function (e) {
    if (e.target.id === "sl2-bydeck") {
      var dp = document.getElementById("sl2-deckpill"); if (dp) dp.classList.toggle("quiet", e.target.checked);
      cmd({ a: "add-option", key: "bydeck", on: e.target.checked });
    }
    if (e.target.id === "sl2-keep") cmd({ a: "add-option", key: "keep", on: e.target.checked });
    if (e.target.id === "sl2-qsep") quickPreview();
    if (e.target.id === "sl2-type") {
      var deck = document.getElementById("sl2-deck"), place = document.getElementById("sl2-place");
      cmd({ a: "add-type", id: e.target.value, deck: deck && deck.value, place: place ? place.value : "" });
    }
  });

  S.onMain.push(function (m) { var first = m.querySelector(".addpage [data-add]"); if (first) first.focus(); });
  S.placeResult = function (label, typed) {
    var r = document.getElementById("sl2-place-res"); if (!r) return;
    r.textContent = label ? "✓ " + label : (typed ? "לא מזוהה עדיין…" : "");
    r.title = r.textContent;
    r.className = label ? "ok" : "muted";
  };
  S.added = function (count, keep) {
    var a = document.getElementById("sl2-added"); if (a) a.textContent = "השאלה נוספה ✓ · נוספו " + count;
    clearAdd(keep);
  };
})();
