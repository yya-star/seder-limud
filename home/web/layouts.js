/* סדר לימוד 2 – the layouts (2.0.35): the deck table (sort, filter, fold), the library's search, the search in a
   deck's desk / notebook, and Ctrl+K – jump to any deck or action. Python sends the data; actions are the usual
   commands, so nothing here decides what a button does. */
(function () {
  "use strict";
  var S = window.SL2;
  if (!S || S._layouts) return;
  S._layouts = true;
  var cmd = S.cmd, handlers = S.handlers;

  function later(fn, ms) { var t; return function () { var a = arguments; clearTimeout(t); t = setTimeout(function () { fn.apply(null, a); }, ms); }; }

  /* ---- the deck table */
  function table() { return document.querySelector("#sl2 .deck-table"); }
  function rows() { var t = table(); return t ? Array.prototype.slice.call(t.tBodies[0].rows) : []; }
  function kids(id) { return rows().filter(function (r) { return r.dataset.parent === String(id); }); }
  function showBranch(id, on) {
    kids(id).forEach(function (r) {
      r.hidden = !on;
      showBranch(r.dataset.id, on && !r.classList.contains("folded"));
    });
  }
  handlers["table-fold"] = function (el, d) {
    var tr = el.closest("tr"); if (!tr) return;
    var folded = tr.classList.toggle("folded");
    el.textContent = folded ? "▸" : "▾";
    showBranch(d.id, !folded);
  };
  function names(full) {
    rows().forEach(function (r) {
      var b = r.querySelector(".tname .name"), s = b && b.querySelector("span"); if (!s) return;
      if (!s.dataset.short) s.dataset.short = s.textContent;
      s.textContent = full ? b.title.replace(/::/g, " › ") : s.dataset.short;
    });
  }
  function applyFilter() {
    var t = table(); if (!t) return;
    var q = ((document.getElementById("sl2-tfilter") || {}).value || "").trim().toLowerCase();
    var due = (document.getElementById("sl2-tdue") || {}).checked;
    var on = !!q || due || t.classList.contains("flat");
    t.classList.toggle("filtering", !!q || due);
    names(on);
    rows().forEach(function (r) {
      if (q || due) {
        r.hidden = (q && r.dataset.name.indexOf(q) < 0) || (due && r.dataset.due === "0");
      } else if (!t.classList.contains("flat")) {
        r.hidden = false;
      } else {
        r.hidden = false;
      }
    });
    if (!q && !due && !t.classList.contains("flat")) {  // back to the tree: folded branches stay folded
      rows().forEach(function (r) { if (r.classList.contains("folded")) showBranch(r.dataset.id, false); });
    }
  }
  var order = null;
  function sortBy(key) {
    var t = table(); if (!t) return;
    var body = t.tBodies[0];
    if (!order) order = rows().slice();
    var dir = t.dataset.sort === key && t.dataset.dir === "down" ? "up" : "down";
    t.dataset.sort = key; t.dataset.dir = dir;
    var list = rows().slice().sort(function (a, b) {
      var x, y;
      if (key === "name") { x = a.dataset.name; y = b.dataset.name; return dir === "down" ? x.localeCompare(y, "he") : y.localeCompare(x, "he"); }
      x = Number(a.dataset[key] || 0); y = Number(b.dataset[key] || 0);
      return dir === "down" ? y - x : x - y;
    });
    list.forEach(function (r) { body.appendChild(r); r.hidden = false; });
    t.classList.add("flat");
    t.querySelectorAll(".sortby").forEach(function (b) { b.dataset.on = b.dataset.sort === key ? dir : ""; });
    applyFilter();
  }
  handlers["table-order"] = function () {
    var t = table(); if (!t || !order) return;
    order.forEach(function (r) { t.tBodies[0].appendChild(r); });
    t.classList.remove("flat"); delete t.dataset.sort;
    t.querySelectorAll(".sortby").forEach(function (b) { b.dataset.on = ""; });
    applyFilter();
  };
  document.addEventListener("click", function (e) {
    var b = e.target && e.target.closest && e.target.closest(".deck-table .sortby");
    if (b) { e.preventDefault(); sortBy(b.dataset.sort); }
  });

  /* ---- searches: the table's filter, the library, a deck's questions */
  var libSearch = later(function (q) { cmd({ a: "library-search", q: q }); }, 250);
  var deskSearch = later(function (el) { cmd({ a: "workspace-page", id: el.dataset.deck, page: 0, q: el.value }); }, 300);
  document.addEventListener("input", function (e) {
    var el = e.target;
    if (!el || !el.id) return;
    if (el.id === "sl2-tfilter") applyFilter();
    else if (el.id === "sl2-lsearch") {
      var lib = document.getElementById("sl2-library"), res = document.getElementById("sl2-lresults");
      var q = el.value.trim();
      if (lib) lib.classList.toggle("searching", q.length >= 2);
      if (res) res.hidden = q.length < 2;
      if (q.length >= 2) libSearch(q);
    } else if (el.id === "sl2-wsearch") deskSearch(el);
  });
  document.addEventListener("change", function (e) { if (e.target && e.target.id === "sl2-tdue") applyFilter(); });

  /* ---- Ctrl+K: jump to a deck or an action */
  var items = [], shown = [], at = 0;
  function close() { var p = document.getElementById("sl2-palette"); if (p) p.remove(); }
  function draw() {
    var p = document.getElementById("sl2-palette"); if (!p) return;
    var words = p.querySelector("input").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    shown = items.filter(function (it) {
      var t = it.t.toLowerCase();
      return words.every(function (w) { return t.indexOf(w) >= 0; });
    }).slice(0, 12);
    at = Math.min(at, Math.max(0, shown.length - 1));
    var ul = p.querySelector("ul"); ul.innerHTML = "";
    shown.forEach(function (it, i) {
      var li = document.createElement("li");
      li.className = i === at ? "on" : "";
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", String(i === at));
      var k = document.createElement("small"); k.textContent = it.k + (it.due ? " · " + it.due : "");
      var t = document.createElement("span"); t.textContent = it.t;
      li.appendChild(t); li.appendChild(k);
      li.addEventListener("mousedown", function (ev) { ev.preventDefault(); at = i; go(); });
      ul.appendChild(li);
    });
    if (!shown.length) { var none = document.createElement("li"); none.className = "none"; none.textContent = "לא נמצא"; ul.appendChild(none); }
  }
  function go() {
    var it = shown[at]; if (!it) return;
    close();
    var c = { a: it.a }; if (it.id) c.id = it.id; if (it.detail) c.detail = it.detail;
    cmd(c);
  }
  S.palette = function (list) {
    items = list || []; at = 0; close();
    var p = document.createElement("div");
    p.id = "sl2-palette";
    p.setAttribute("role", "dialog"); p.setAttribute("aria-label", "קפיצה לחפיסה או לפעולה");
    p.innerHTML = '<div class="box"><input placeholder="חפיסה או פעולה… (Esc – סגירה)" aria-label="חיפוש"><ul role="listbox"></ul></div>';
    (S.root() || document.body).appendChild(p);
    var input = p.querySelector("input");
    input.addEventListener("input", function () { at = 0; draw(); });
    input.addEventListener("keydown", function (e) {
      if (e.key === "Escape") { e.preventDefault(); close(); }
      else if (e.key === "ArrowDown") { e.preventDefault(); at = Math.min(at + 1, shown.length - 1); draw(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); at = Math.max(at - 1, 0); draw(); }
      else if (e.key === "Enter") { e.preventDefault(); go(); }
      e.stopPropagation();
    });
    p.addEventListener("mousedown", function (e) { if (e.target === p) close(); });
    draw();
    input.focus();
  };
  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && !e.altKey && (e.key === "k" || e.key === "K" || e.code === "KeyK") && S.root()) {
      e.preventDefault();
      if (document.getElementById("sl2-palette")) close(); else cmd({ a: "palette" });
    }
  });

  /* ---- (2.0.36) Focus: "⋯ כל הפעולות" opens the usual buttons; the main button gets the keyboard (Enter starts) */
  handlers["focus-more"] = function (el) {
    var box = document.getElementById("sl2-focus-tools"); if (!box) return;
    box.hidden = !box.hidden;
    el.setAttribute("aria-expanded", String(!box.hidden));
  };
  function focusStart() { var b = document.querySelector("#sl2 .focus-start"); if (b && !document.getElementById("sl2-palette")) b.focus(); }
  if (S.onMain) S.onMain.push(focusStart);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", focusStart); else setTimeout(focusStart, 0);
})();