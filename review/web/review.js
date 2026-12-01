/* סדר לימוד 2 – the study screen: editing on the card, arrows, "why is this here". */
(function () {
  "use strict";
  var send = function (o) { try { pycmd("slr:" + JSON.stringify(o)); } catch (e) { /* not in Anki */ } };
  var opts = { trigger: "click", edit: true, arrows: true, answer: false };
  var editing = null, original = "", timer = null;

  function bar() {
    var b = document.getElementById("slr-bar");
    if (b) return b;
    b = document.createElement("div");
    b.id = "slr-bar";
    b.innerHTML = '<button data-c="bold"><b>B</b></button><button data-c="italic"><i>I</i></button>' +
      '<button data-c="underline"><u>U</u></button><button data-c="hilite"><mark>ab</mark></button>' +
      '<button data-c="removeFormat">⌫</button><span class="sep"></span>' +
      '<button data-c="done">סיום</button><span class="hint">Esc מבטל</span>';
    b.addEventListener("mousedown", function (e) {
      var btn = e.target.closest("button"); if (!btn) return;
      e.preventDefault();
      var c = btn.dataset.c;
      if (c === "done") { stop(true); return; }
      if (c === "hilite") document.execCommand("hiliteColor", false, "#f6e7a8"); else document.execCommand(c, false, null);
      save();
    });
    document.body.appendChild(b);
    return b;
  }

  function save() {
    if (!editing) return;
    send({ a: "save", i: editing.dataset.f, html: editing.innerHTML });
  }

  function start(f) {
    if (editing === f) return;
    if (editing) stop(true);
    editing = f; original = f.innerHTML;
    f.contentEditable = "true"; f.classList.add("editing"); f.focus();
    document.documentElement.classList.add("slr-editing");
    var b = bar(); b.style.display = "flex";
    send({ a: "edit-start" });
  }

  function stop(keep) {
    if (!editing) return;
    var f = editing;
    if (!keep) { f.innerHTML = original; }
    clearTimeout(timer);
    send({ a: "save", i: f.dataset.f, html: f.innerHTML });
    f.contentEditable = "false"; f.classList.remove("editing");
    editing = null;
    document.documentElement.classList.remove("slr-editing");
    var b = document.getElementById("slr-bar"); if (b) b.style.display = "none";
    send({ a: "edit-end" });
  }

  function wanted(e) {
    if (opts.trigger === "dbl") return e.type === "dblclick";
    if (opts.trigger === "ctrl") return e.type === "click" && (e.ctrlKey || e.metaKey);
    return e.type === "click";
  }

  function onPointer(e) {
    var inPanel = e.target.closest && e.target.closest("#slr-p-fields");  // F2: editable also without editing on the card
    if (!opts.edit && !inPanel && !editing) return;
    var f = e.target.closest && e.target.closest(".slr-f");
    if (f && !opts.edit && !inPanel) f = null;
    if (f && wanted(e)) { if (e.target.closest("a")) return; start(f); return; }
    if (editing && !e.target.closest("#slr-bar") && !e.target.closest(".slr-f.editing")) stop(true);
  }
  document.addEventListener("click", onPointer, true);
  document.addEventListener("dblclick", onPointer, true);

  document.addEventListener("input", function (e) {
    if (!editing || !editing.contains(e.target)) return;
    clearTimeout(timer); timer = setTimeout(save, 500);
  });
  document.addEventListener("focusout", function (e) {
    if (editing && e.target === editing) { clearTimeout(timer); save(); }
  });

  var ARROWS = { ArrowLeft: 4, ArrowDown: 3, ArrowRight: 2 };  // ↑ shows the answer (on the question side)
  document.addEventListener("keydown", function (e) {
    if (editing) {
      if (e.key === "Escape") { e.preventDefault(); stop(false); }
      else if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); stop(true); }
      e.stopPropagation();
      return;
    }
    if (!opts.answer && window.slmcPick && document.querySelector(".sl-mc[data-side=front]") && /^[1-5]$/.test(e.key) && !e.ctrlKey && !e.altKey && !e.metaKey) {
      e.preventDefault(); e.stopPropagation(); window.slmcPick(+e.key - 1); return;
    }
    if (opts.arrows && !opts.answer && e.key === "ArrowUp" && !e.ctrlKey && !e.altKey && !e.metaKey) {
      e.preventDefault(); pycmd("ans"); return;
    }
    if (opts.arrows && opts.answer && ARROWS[e.key] && !e.ctrlKey && !e.altKey && !e.metaKey) {
      e.preventDefault(); pycmd("ease" + ARROWS[e.key]);
    }
  }, true);

  function fit() {
    var c = document.getElementById("slr");
    if (!c || !c.classList.contains("fit") || c.classList.contains("plain")) return;
    c.style.fontSize = "";
    var size = parseFloat(getComputedStyle(c).fontSize), room = window.innerHeight - 90;
    if (Array.from(c.classList).some(function (s) { return s.indexOf("layout-") === 0; })) {
      room = Math.max(100, window.innerHeight - Math.max(0, c.getBoundingClientRect().top) - 18);
    }
    while (c.offsetHeight > room && size > 17) { size -= 1; c.style.fontSize = size + "px"; }
  }
  window.addEventListener("resize", fit);

  /* "שאלה מזה": text marked on the card offers a new question from it, at the same place */
  document.addEventListener("mouseup", function (e) {
    if (e.target.id === "slr-qfrom") return;
    setTimeout(function () {
      var b = document.getElementById("slr-qfrom"), sel = window.getSelection(), text = sel ? String(sel).trim() : "";
      var node = sel && sel.rangeCount ? sel.getRangeAt(0).commonAncestorContainer : null;
      var host = node && (node.nodeType === 1 ? node : node.parentElement);
      if (!opts.qfrom || editing || text.length < 2 || !host || !host.closest("#slr")) { if (b) b.remove(); return; }
      if (!b) {
        b = document.createElement("div"); b.id = "slr-qfrom"; b.textContent = "＋ שאלה מזה";
        b.title = "שאלה חדשה באותו מקום, כשהקטע המסומן כבר בתשובה";
        b.addEventListener("mousedown", function (ev) {
          ev.preventDefault(); ev.stopPropagation(); send({ a: "qfrom", text: b.dataset.text }); b.remove();
        });
        document.body.appendChild(b);
      }
      var r = sel.getRangeAt(0).getBoundingClientRect();
      b.dataset.text = text; b.style.top = Math.max(4, r.top - 34) + "px"; b.style.left = Math.max(4, r.left) + "px";
    }, 0);
  });

  window.SLR = {
    setup: function (o) {
      for (var k in o) opts[k] = o[k];
      document.documentElement.classList.toggle("slr-edit-on", !!opts.edit);
      document.documentElement.setAttribute("data-slr-trigger", opts.trigger);
      if (editing && !document.body.contains(editing)) { editing = null; send({ a: "edit-end" }); }
      var w = document.getElementById("slr-why"); if (w) w.remove();
      var q = document.getElementById("slr-qfrom"); if (q) q.remove();
      fit();
    },
    fit: fit,
    why: function (lines) {
      var w = document.getElementById("slr-why");
      if (w) { w.remove(); return; }
      w = document.createElement("div"); w.id = "slr-why";
      w.innerHTML = '<b>למה השאלה הזו כאן?</b>' + lines.map(function (l) { return "<p>" + l + "</p>"; }).join("") +
        '<small>לעיון בלבד – שום דבר לא משתנה. W סוגר.</small>';
      w.addEventListener("click", function () { w.remove(); });
      var top = document.getElementById("slr");
      (top && top.parentNode ? top.parentNode : document.body).insertBefore(w, top || null);
    },
    editing: function () { return !!editing; },

    /* the arrows on each side of the card: the next / previous question without answering */
    nav: function (n) {
      ["slr-nav-prev", "slr-nav-next"].forEach(function (id) { var e = document.getElementById(id); if (e) e.remove(); });
      if (n < 2) return;
      function mk(id, txt, tip, d) {
        var b = document.createElement("div"); b.id = id; b.className = "slr-nav"; b.textContent = txt; b.title = tip;
        b.addEventListener("click", function (e) { e.preventDefault(); e.stopPropagation(); send({ a: "nav", d: d }); });
        document.body.appendChild(b);
      }
      mk("slr-nav-next", "›", "לשאלה הבאה בלי לענות (Alt+→) · " + n + " בתור", 1);
      mk("slr-nav-prev", "‹", "לשאלה הקודמת (Alt+←)", -1);
    },

    /* panels: "fields" (every field, F2) under the card, "decks" (Ctrl+L) on the side. '' removes it. */
    panel: function (name, h) {
      var id = "slr-p-" + name, p = document.getElementById(id);
      if (!h) { if (p) p.remove(); document.documentElement.classList.toggle("slr-has-" + name, false); return; }
      if (!p) {
        p = document.createElement("div"); p.id = id; p.className = "slr-panel " + name;
        p.addEventListener("click", function (e) {
          var d = e.target.closest("[data-deck]"); if (d) { send({ a: "deck", id: d.dataset.deck }); return; }
          if (e.target.closest(".x")) { p.remove(); document.documentElement.classList.remove("slr-has-" + name); send({ a: "panel-close", name: name }); }
        });
        if (name === "fields") { var c = document.getElementById("slr"); (c && c.parentNode ? c.parentNode : document.body).appendChild(p); }
        else document.body.appendChild(p);
      }
      p.innerHTML = '<button class="x" title="סגירה">✕</button>' + h;
      document.documentElement.classList.toggle("slr-has-" + name, true);
    },

    /* Ctrl+wheel = the card's width (the text keeps its size, also against Anki's own zoom) */
    zoom: function (z, w) {
      var r = document.documentElement;
      if (!z) { r.classList.remove("slr-fixzoom"); return; }
      zoomState.z = +z || 1; if (w && !zoomState.touched) zoomState.w = +w;
      r.classList.add("slr-fixzoom");
      r.style.setProperty("--slrk", String(1 / zoomState.z));
      r.style.setProperty("--slrw", zoomState.w + "px");
    }
  };

  var zoomState = { z: 1, w: 860, touched: false }, zoomTimer = null, zoomTip = null;
  function setWidth(w) {
    zoomState.w = Math.max(320, Math.min(1600, Math.round(w))); zoomState.touched = true;
    document.documentElement.style.setProperty("--slrw", zoomState.w + "px");
    if (!zoomTip) { zoomTip = document.createElement("div"); zoomTip.id = "slr-ztip"; document.body.appendChild(zoomTip); }
    zoomTip.textContent = "רוחב הכרטיס: " + Math.round(100 * zoomState.w / 860) + "%"; zoomTip.style.display = "block";
    clearTimeout(zoomTip._t); zoomTip._t = setTimeout(function () { zoomTip.style.display = "none"; }, 1200);
    clearTimeout(zoomTimer); zoomTimer = setTimeout(function () { send({ a: "cardw", w: zoomState.w }); }, 500);
  }
  window.addEventListener("wheel", function (e) {
    if (!e.ctrlKey || !document.documentElement.classList.contains("slr-fixzoom")) return;
    e.preventDefault(); e.stopPropagation();
    setWidth(zoomState.w * (e.deltaY > 0 ? 1.1 : 1 / 1.1));  /* back = wider (more words a line), forward = narrower */
  }, { passive: false, capture: true });
  window.addEventListener("keydown", function (e) {
    if (e.ctrlKey && !e.altKey && e.key === "0" && document.documentElement.classList.contains("slr-fixzoom")) {
      e.preventDefault(); setWidth(860);
    }
  }, true);
})();
