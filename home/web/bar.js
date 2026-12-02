/* (2.0.47) The bar inside Anki's top toolbar (home/bar.py): clicks go to Python as pycmd("sl2:{…}");
   buttons that don't fit in the width are hidden and offered in "עוד"; the number on "לימוד יומי" is updated
   without drawing the bar again (SL2BAR.count). */
(function () {
  "use strict";
  if (window.SL2BAR) return;
  var send = function (o) { try { pycmd("sl2:" + JSON.stringify(o)); } catch (e) { /* not in Anki */ } };
  function bar() { return document.querySelector('#sl2[data-host="bar"] > header.top'); }

  function fit() {
    var h = bar(); if (!h) return;
    var items = Array.prototype.slice.call(h.querySelectorAll(":scope > button[data-bar]:not(.bar-more), :scope > button[data-act=bar-group]"));
    items.forEach(function (b) { b.hidden = false; });
    var more = h.querySelector(".bar-more");
    var hidden = [];
    /* hide from the end (the far side) until the row fits */
    for (var i = items.length - 1; i >= 0 && h.scrollWidth > h.clientWidth + 1; i--) {
      if (items[i].dataset.bar === "study-all") continue;
      items[i].hidden = true;
      if (items[i].dataset.bar) hidden.unshift(items[i].dataset.bar);
    }
    if (more) more.dataset.hidden = hidden.join("\n");  /* (ids of Anki's menus may hold commas) */
  }

  document.addEventListener("click", function (e) {
    var el = e.target.closest('#sl2[data-host="bar"] [data-act]');
    if (!el) return;
    e.preventDefault();
    var o = {};
    for (var k in el.dataset) { if (k !== "act" && k !== "bar") o[k] = el.dataset[k]; }
    o.a = el.dataset.act;
    send(o);
  }, true);

  var t = null;
  window.addEventListener("resize", function () { clearTimeout(t); t = setTimeout(fit, 80); });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fit); else setTimeout(fit, 0);

  window.SL2BAR = {
    count: function (n) {
      var el = document.getElementById("sl2-total"); if (!el) return;
      el.textContent = el.classList.contains("badge") ? (n ? String(n) : "") : n + " ממתינות";
    },
    fit: fit
  };
})();
