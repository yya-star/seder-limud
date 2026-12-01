/* סדר לימוד 2 – the home screen's behaviour, the core: every action is sent to Python as
   pycmd("sl2:{json}"); Python answers by calling SL2.* to update a part of the page.

   The topics live in their own files, loaded after this one and adding to SL2:
     add.js    adding a question, adding many at once
     exam.js   exams, practice and custom study
     guide.js  the tour and the hover tips
   A topic adds click handlers to SL2.handlers (by data-act) and page hooks to SL2.onMain. */
(function () {
  "use strict";
  if (window.SL2 && window.SL2.ready) return;
  var root = function () { return document.getElementById("sl2"); };
  var cmd = function (o) { try { pycmd("sl2:" + JSON.stringify(o)); } catch (e) { /* not in Anki */ } };
  var timers = {};
  var later = function (key, ms, fn) { clearTimeout(timers[key]); timers[key] = setTimeout(fn, ms); };
  var cancel = function (key) { if (timers[key]) { clearTimeout(timers[key]); delete timers[key]; return true; } return false; };

  function data(el) {
    var o = {};
    for (var k in el.dataset) { if (k !== "act") o[k] = el.dataset[k]; }
    return o;
  }

  function select(el) {
    var r = root(); if (!r) return;
    r.querySelectorAll(".row.sel, .q.sel").forEach(function (x) { x.classList.remove("sel"); });
    if (!el) return;
    var row = el.closest(".row") || (el.classList.contains("q") ? el : null);
    if (row) row.classList.add("sel");
  }

  /* the trees: opening branches (a deck's questions and a book's places load the first time) */
  var handlers = {
    "toggle": function (el) {
      var node = el.closest(".node"); node.classList.toggle("open");
      el.textContent = node.classList.contains("open") ? "▾" : (el.textContent ? "▸" : "");
    },
    "toggle-deck": function (el, d) {
      var node = el.closest(".node"); node.classList.toggle("open");
      var open = node.classList.contains("open");
      el.textContent = open ? "▾" : "▸";
      cmd({ a: "deck-open", id: d.id, open: open });
      if (open) {
        var kids = document.getElementById("sl2-deck-children-" + d.id);
        if (kids && kids.hasAttribute("data-deferred")) cmd({ a: "deck-branch", id: d.id });
        else loadShownCards(node);
      }
    },
    "deck-cards": function (el, d) {
      var node = el.closest(".node");
      var box = document.getElementById("sl2-cards-" + d.id);
      if (!node.classList.contains("open") && box && !box.childElementCount) cmd({ a: "deck-cards", id: d.id });
      node.classList.toggle("open");
      var c = node.querySelector(".caret"); if (c) c.textContent = node.classList.contains("open") ? "▾" : "▸";
    },
    "toggle-sec": function (el) {
      var node = el.closest(".node"); node.classList.toggle("open");
      var c = node.querySelector(".caret"); if (c) c.textContent = node.classList.contains("open") ? "▾" : "▸";
    },
    "toggle-filtered": function (el) {
      var node = el.closest(".node"); node.classList.toggle("open");
      var c = node.querySelector(".caret"); if (c) c.textContent = node.classList.contains("open") ? "▾" : "▸";
      cmd({ a: "toggle-filtered", open: node.classList.contains("open") });
    },
    "open-book": function (el, d) {
      var node = el.closest(".node");
      var box = document.getElementById(d.target || ("sl2-book-mine-" + d.book));
      if (!node.classList.contains("open") && box && !box.childElementCount)
        cmd({ a: "open-book", book: d.book, target: d.target, full: d.full });
      node.classList.toggle("open");
      el.textContent = node.classList.contains("open") ? "▾" : "▸";
    },
    /* a siman of the Shulchan Aruch: its seifim load the first time it opens */
    "open-part": function (el, d) {
      var node = el.closest(".node");
      var box = document.getElementById(d.target);
      if (!node.classList.contains("open") && box && !box.childElementCount)
        cmd({ a: "open-part", book: d.book, key: d.key, target: d.target });
      node.classList.toggle("open");
      el.textContent = node.classList.contains("open") ? "▾" : "▸";
    },
    /* the guide line on the right of an open branch: closes that level */
    "collapse-level": function (el) {
      var node = el.closest(".node"); if (!node) return;
      closeNode(node);
      var deckRow = node.querySelector(":scope > .row.deck[data-id]");
      if (deckRow) cmd({ a: "deck-open", id: deckRow.dataset.id, open: false });
      if (node.classList.contains("fgroup")) cmd({ a: "toggle-filtered", open: false });
      var row = node.querySelector(":scope > .row"); if (row && row.scrollIntoView) row.scrollIntoView({ block: "nearest" });
    },
    /* ⊟ at the top of the sidebar: close the whole tree that is shown */
    "collapse-all": function () {
      var decks = document.getElementById("sl2-decks"), books = document.getElementById("sl2-books");
      var tree = decks && !decks.hidden ? decks : books;
      if (!tree) return;
      var ids = [];
      tree.querySelectorAll(".node.open").forEach(function (n) {
        closeNode(n);
        var r = n.querySelector(":scope > .row.deck[data-id]"); if (r) ids.push(r.dataset.id);
      });
      if (tree === decks) {
        var closed = new Set(ids);
        tree.querySelectorAll(".row.deck[data-id]").forEach(function (r) {
          if (r.closest(".node").querySelector(":scope > .kids")) closed.add(r.dataset.id);
        });
        cmd({ a: "collapse-decks", ids: Array.from(closed) });
      }
      tree.scrollTop = 0;
    }
  };

  /* "כל השאלות כאן": reading through a place – show the answer, ↑ ↓ between the questions */
  function reveal(card, show) {
    var a = card.querySelector(".a-side"); if (!a) return;
    a.hidden = show === undefined ? !a.hidden : !show;
    var b = card.querySelector("[data-act=read-reveal]"); if (b) b.textContent = a.hidden ? "הצגת התשובה" : "הסתרת התשובה";
  }
  function current(card) {
    root().querySelectorAll(".readcard.cur").forEach(function (c) { c.classList.remove("cur"); });
    card.classList.add("cur");
  }
  handlers["read-reveal"] = function (el) { var c = el.closest(".readcard"); current(c); reveal(c); };
  handlers["read-all"] = function (el) {
    var show = el.textContent.indexOf("הצגת") === 0;
    root().querySelectorAll(".readcard").forEach(function (c) { reveal(c, show); });
    el.textContent = show ? "הסתרת כל התשובות" : "הצגת כל התשובות";
  };
  document.addEventListener("keydown", function (e) {
    var cur = root() && root().querySelector(".readpage .readcard.cur");
    if (!cur || e.ctrlKey || e.altKey || e.metaKey || /^(INPUT|SELECT|TEXTAREA|BUTTON)$/.test(e.target.tagName)) return;
    if (e.key === " ") { e.preventDefault(); reveal(cur); return; }
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    var all = Array.prototype.slice.call(root().querySelectorAll(".readcard"));
    var next = all[all.indexOf(cur) + (e.key === "ArrowDown" ? 1 : -1)];
    e.preventDefault();
    if (next) { current(next); next.scrollIntoView({ block: "center" }); }
  });

  /* ★ my books and places (books_favorites) */
  handlers["fav"] = function (el, d) {
    var on = !el.classList.contains("on");
    root().querySelectorAll('[data-act=fav][data-book="' + d.book + '"][data-key="' + d.key + '"]').forEach(function (b) {
      b.classList.toggle("on", on); b.textContent = on ? "★" : "☆";
    });
    cmd({ a: "fav", book: d.book, key: d.key, on: on });
  };

  /* "שאלה מזה": text marked in a question / answer offers a new question from it */
  function qfromButton() {
    var b = document.getElementById("sl2-qfrom");
    if (b) return b;
    b = document.createElement("button"); b.id = "sl2-qfrom"; b.textContent = "＋ שאלה מזה"; b.hidden = true;
    b.title = "שאלה חדשה באותו מקום, כשהקטע המסומן כבר בתשובה";
    b.addEventListener("mousedown", function (e) {
      e.preventDefault(); e.stopPropagation();
      cmd({ a: "qfrom", cid: b.dataset.cid, text: b.dataset.text }); b.hidden = true;
    });
    root().appendChild(b);
    return b;
  }
  document.addEventListener("mouseup", function (e) {
    if (!root() || e.target.id === "sl2-qfrom") return;
    setTimeout(function () {
      var sel = window.getSelection(), text = sel ? String(sel).trim() : "";
      var node = sel && sel.rangeCount ? sel.getRangeAt(0).commonAncestorContainer : null;
      var host = node && (node.nodeType === 1 ? node : node.parentElement);
      var card = host && host.closest && host.closest("#sl2[data-qfrom] .paper[data-cid]");
      var old = document.getElementById("sl2-qfrom");
      if (!card || text.length < 2) { if (old) old.hidden = true; return; }
      var b = qfromButton(), r = sel.getRangeAt(0).getBoundingClientRect();
      b.dataset.cid = card.dataset.cid; b.dataset.text = text; b.hidden = false;
      b.style.top = Math.max(4, r.top - 34) + "px"; b.style.left = Math.max(4, r.left) + "px";
    }, 0);
  });

  /* picking several questions in the sidebar */
  var lastPick = null;
  function multiOn() { return !!document.getElementById("sl2-multibar"); }
  function picked() {
    var seen = {}, out = [];
    root().querySelectorAll(".side .q.picked[data-id]").forEach(function (q) {
      if (!seen[q.dataset.id]) { seen[q.dataset.id] = 1; out.push(q.dataset.id); }
    });
    return out;
  }
  function showBar() {
    var bar = document.getElementById("sl2-multibar"); if (!bar) return;
    var n = picked().length;
    bar.hidden = !n;
    var c = document.getElementById("sl2-multicount"); if (c) c.textContent = n + " נבחרו";
  }
  function pick(q, range) {
    if (range && lastPick && lastPick.isConnected) {
      var all = Array.prototype.slice.call(root().querySelectorAll(".side .q[data-act=card]"))
        .filter(function (x) { return x.offsetParent !== null; });  // the ones on screen, in order
      var a = all.indexOf(lastPick), b = all.indexOf(q);
      if (a >= 0 && b >= 0) {
        all.slice(Math.min(a, b), Math.max(a, b) + 1).forEach(function (x) { x.classList.add("picked"); });
        showBar(); return;
      }
    }
    q.classList.toggle("picked");
    lastPick = q;
    showBar();
  }
  function clearPicks() {
    root().querySelectorAll(".side .q.picked").forEach(function (q) { q.classList.remove("picked"); });
    lastPick = null; showBar();
  }
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && root() && root().querySelector(".side .q.picked")) clearPicks();
  });
  handlers["multi-done"] = clearPicks;  // Python, after an action on the picked questions

  /* the question lists that are now on screen (every branch above them open) and not loaded yet */
  function loadShownCards(top) {
    top.querySelectorAll(".cards[id^='sl2-cards-']").forEach(function (box) {
      if (box.childElementCount) return;
      for (var n = box.closest(".node"); n; n = n.parentElement && n.parentElement.closest(".node")) {
        if (!n.classList.contains("open")) return;
        if (n === top) break;
      }
      cmd({ a: "deck-cards", id: box.id.replace("sl2-cards-", ""), own: box.dataset.own });
    });
  }

  function closeNode(node) {
    node.classList.remove("open");
    var c = node.querySelector(":scope > .row > .caret");
    if (c && c.textContent) c.textContent = "▸";
  }

  document.addEventListener("click", function (e) {
    var cmdBtn = e.target.closest("[data-cmd]");
    if (cmdBtn && root() && root().contains(cmdBtn)) {
      e.preventDefault();
      var c = cmdBtn.dataset.cmd;
      if (c === "hilite") document.execCommand("hiliteColor", false, "#f6e7a8");
      else document.execCommand(c, false, null);
      return;
    }
    var el = e.target.closest("[data-act]");
    if (!el || !root() || !root().contains(el)) return;
    var act = el.dataset.act, d = data(el);
    /* several questions: Ctrl+click adds / removes one, Shift+click a range (multi_select) */
    if (act === "card" && el.classList.contains("q") && (e.ctrlKey || e.metaKey || e.shiftKey) && multiOn()) {
      e.preventDefault(); pick(el, e.shiftKey); return;
    }
    if (act === "multi") { var ids = picked(); if (ids.length) cmd({ a: "multi", op: d.op, ids: ids }); return; }
    if (act === "multi-clear") { clearPicks(); return; }
    if (handlers[act]) { handlers[act](el, d); return; }
    if (["deck", "card", "place"].indexOf(act) >= 0) select(el);
    d.a = act;
    if (act === "new-subdeck" && !d.id) {
      var sel = root().querySelector(".row.deck.sel"); if (sel) d.id = sel.dataset.id;
    }
    if ((act === "add" || act === "add-type") && !d.deck && el.closest(".deckhead")) {  // + שאלה / + רב ברירה above the tree
      var seld = root().querySelector("#sl2-decks .row.deck.sel"); if (seld) d.deck = seld.dataset.id;
    }
    cmd(d);
  });

  /* searching: a question, a place in the books */
  document.addEventListener("keydown", function (e) {
    if (e.target && e.target.id === "sl2-search" && e.key === "Enter") cmd({ a: "search", text: e.target.value });
    if (e.target && e.target.id === "sl2-pfind" && e.key === "Enter") cmd({ a: "place-find", text: e.target.value });
    if ((e.ctrlKey || e.metaKey) && (e.key === "f" || e.key === "F") && root()) {
      var s = document.getElementById("sl2-search"); if (s) { e.preventDefault(); s.focus(); s.select(); }
    }
  });

  /* editing a question on its page: saved as you type, and at once on leaving the field */
  function saveField(f) {
    cmd({ a: "save", nid: f.dataset.nid, i: f.dataset.i, html: f.innerHTML });
    var s = document.getElementById("sl2-saved"); if (s) s.textContent = "נשמר ✓";
  }
  document.addEventListener("input", function (e) {
    var f = e.target.closest && e.target.closest(".field.edit[data-nid]");
    if (!f) return;
    var saved = document.getElementById("sl2-saved"); if (saved) saved.textContent = "שומר…";
    var key = "save" + f.dataset.nid + "_" + f.dataset.i;
    later(key, 500, function () { delete timers[key]; saveField(f); });
  });
  document.addEventListener("focusout", function (e) {
    var f = e.target.closest && e.target.closest(".field.edit[data-nid]");
    if (!f) return;
    cancel("save" + f.dataset.nid + "_" + f.dataset.i);
    saveField(f);
  });

  /* dragging a question: onto a place in the books tree (its place), or onto a deck (moved to that deck) */
  var DROP = ".row.drop, .row.dropdeck";
  document.addEventListener("dragstart", function (e) {
    var q = e.target.closest && e.target.closest(".q[draggable=true]");
    if (q) {
      // a picked question carries all the picked ones with it
      var ids = q.classList.contains("picked") ? picked() : [q.dataset.id];
      e.dataTransfer.setData("text/sl2-card", ids.join(","));
      e.dataTransfer.effectAllowed = "move";
      cmd({ a: "drag", on: 1 });  // Anki's web view drops nothing unless allowed – only while a question is dragged
    }
  });
  document.addEventListener("dragend", function () { cmd({ a: "drag", on: 0 }); });
  document.addEventListener("dragover", function (e) {
    var row = e.target.closest && e.target.closest(DROP);
    if (row) { e.preventDefault(); e.dataTransfer.dropEffect = "move"; row.classList.add("drop-hover"); }
  });
  document.addEventListener("dragleave", function (e) {
    var row = e.target.closest && e.target.closest(DROP); if (row) row.classList.remove("drop-hover");
  });
  document.addEventListener("drop", function (e) {
    var row = e.target.closest && e.target.closest(DROP);
    if (!row) return;
    e.preventDefault(); row.classList.remove("drop-hover");
    var id = e.dataTransfer.getData("text/sl2-card");
    if (!id) return;
    var ids = id.split(",");
    if (row.classList.contains("dropdeck")) cmd({ a: "move-deck", id: ids[0], ids: ids, deck: row.dataset.id });
    else cmd({ a: "move", id: ids[0], ids: ids, book: row.dataset.book, key: row.dataset.key });
    if (ids.length > 1) clearPicks();
  });

  /* the sidebar's width: drag the line between it and the page (a double click puts it back) */
  var resizing = null;
  document.addEventListener("mousedown", function (e) {
    var h = e.target.closest && e.target.closest(".side-resize"); if (!h) return;
    if (e.target.closest(".side-toggle")) { e.preventDefault(); return; }
    if (root().classList.contains("side-hidden")) return;
    var side = root() && root().querySelector(".side"); if (!side) return;
    e.preventDefault();
    resizing = { side: side, right: side.getBoundingClientRect().right };
    document.documentElement.classList.add("sl2-resizing");
  });
  document.addEventListener("mousemove", function (e) {
    if (!resizing) return;
    var w = Math.max(200, Math.min(640, Math.round(resizing.right - e.clientX)));
    resizing.side.style.width = w + "px";
  });
  document.addEventListener("mouseup", function () {
    if (!resizing) return;
    var w = parseInt(resizing.side.style.width, 10) || 0;
    resizing = null;
    document.documentElement.classList.remove("sl2-resizing");
    cmd({ a: "side-width", w: w });
  });
  document.addEventListener("dblclick", function (e) {
    var h = e.target.closest && e.target.closest(".side-resize"); if (!h) return;
    if (e.target.closest(".side-toggle") || root().classList.contains("side-hidden")) return;
    var side = root() && root().querySelector(".side"); if (side) side.style.width = "";
    cmd({ a: "side-width", w: 0 });
  });

  /* the decks' head row in a narrow sidebar: the buttons lose their icons, then their words (the title stays) */
  function fitHead() {
    var row = root() && root().querySelector(".deckhead-row"); if (!row) return;
    row.classList.remove("tight", "tighter");
    if (row.scrollWidth > row.clientWidth + 1) row.classList.add("tight");
    if (row.scrollWidth > row.clientWidth + 1) { row.classList.remove("tight"); row.classList.add("tighter"); }
  }
  function initFit() {
    var row = root() && root().querySelector(".deckhead-row"); if (!row) return;
    fitHead();
    if (window.ResizeObserver) new ResizeObserver(fitHead).observe(row);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initFit); else initFit();

  window.SL2 = {
    ready: true, fitHead: fitHead,
    cmd: cmd, later: later, root: root, handlers: handlers,
    onMain: [],  // functions run after the main area gets a new page
    setMain: function (h) {
      var m = document.getElementById("sl2-main"); if (!m) return;
      m.innerHTML = h; m.scrollTop = 0;
      SL2.onMain.forEach(function (fn) { try { fn(m); } catch (e) { console.error(e); } });
    },
    fill: function (id, h) { var el = document.getElementById(id); if (el) el.innerHTML = h; },
    fillDeckBranch: function (id, html) {
      var kids = document.getElementById("sl2-deck-children-" + id);
      if (!kids || !kids.hasAttribute("data-deferred") || !kids.parentElement.classList.contains("open")) return;
      kids.insertAdjacentHTML("beforeend", html);
      kids.removeAttribute("data-deferred");
    },
    sideMode: function (mode) {
      var books = mode === "books";
      ["sl2-decks", "sl2-deckbtns"].forEach(function (id) { var el = document.getElementById(id); if (el) el.hidden = books; });
      var b = document.getElementById("sl2-books"); if (b) b.hidden = !books;
      root().querySelectorAll(".seg [data-act=side]").forEach(function (x) { x.classList.toggle("on", x.dataset.mode === mode); });
    }
  };
})();

(function (S) {
  S.handlers["sidebar-switch"] = function (button) {
    // (29-Astra) the page keeps its scroll position; the sidebar comes back at its width
    var main = document.getElementById("sl2-main");
    var scroll = main.scrollTop;
    var hidden = S.root().classList.toggle("side-hidden");
    main.scrollTop = scroll;
    // (2.0.39) every toggle (the corner, the top-row button) says the same
    document.querySelectorAll("#sl2 [data-act=sidebar-switch]").forEach(function (b) {
      b.title = hidden ? "הצג סרגל צד" : "הסתר סרגל צד";
      b.setAttribute("aria-label", b.title);
      b.setAttribute("aria-expanded", String(!hidden));
    });
    button.setAttribute("aria-expanded", String(!hidden));
    S.cmd({a:"sidebar-hidden", hidden:hidden});
  };
  S.handlers["workspace-pick"] = function (button, data) {
    var box = button.closest(".workspace");
    box.classList.add("reading");
    box.querySelectorAll(".workindex button").forEach(function (item) {
      item.setAttribute("aria-current", String(item === button));
    });
    if (box.classList.contains("notebook")) {
      document.getElementById("entry-" + data.id).scrollIntoView({block:"nearest"});
    } else {
      S.cmd({a:"workspace-detail", id:data.id});
    }
  };
  S.handlers["workspace-back"] = function (button) {
    var box = button.closest(".workspace");
    box.classList.remove("reading");
    var selected = box.querySelector('[aria-current="true"]');
    if (selected) selected.focus();
  };
  document.addEventListener("keydown", function (event) {
    // (2.0.33) the target can be the document itself (no .closest) – every key press threw an error before
    var button = event.target && event.target.closest && event.target.closest(".workindex button");
    if (!button) return;
    var next = event.key === "ArrowDown" ? button.nextElementSibling :
               event.key === "ArrowUp" ? button.previousElementSibling : null;
    if (next) { event.preventDefault(); next.focus(); next.click(); }
  });
})(window.SL2);
