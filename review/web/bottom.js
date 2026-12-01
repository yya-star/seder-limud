/* סדר לימוד 2 – the answer buttons: the key on each button, the missing space in "3ימים",
   and the options sent from Python (SLRB.setup): size, keys, intervals hidden, the ease hint. */
(function () {
  "use strict";
  var KEYS = { "1": "1", "2": "2", "3": "3", "4": "4" };
  var opts = { styled: true, size: "large", keys: true, noint: false, scroll: false, hint: "" };
  function fix() {
    document.querySelectorAll("#middle .nobold").forEach(function (s) {
      var t = s.textContent, f = t.replace(/(\d)([⁦-⁩‎‏]*)(?=[֐-׿])/g, "$1$2 ")
        .replace(/(^|[^\d⁦-⁩])[⁦-⁩]?1[⁦-⁩]? ימים/, "$1יום אחד");
      if (f !== t) s.textContent = f;
    });
    document.querySelectorAll("#middle button[data-ease]").forEach(function (b) {
      if (!b.querySelector(".slr-key")) {
        var k = document.createElement("span"); k.className = "slr-key"; k.textContent = KEYS[b.dataset.ease] || "";
        b.appendChild(k);
      }
    });
    var a = document.getElementById("ansbut");
    if (a && !a.querySelector(".slr-key")) {
      var k2 = document.createElement("span"); k2.className = "slr-key"; k2.textContent = "רווח"; a.appendChild(k2);
    }
    var h = document.getElementById("slr-ease-hint");
    if (opts.hint && document.querySelector("#middle button[data-ease]")) {
      if (!h) { h = document.createElement("div"); h.id = "slr-ease-hint"; (document.getElementById("outer") || document.body).appendChild(h); }
      if (h.textContent !== opts.hint) h.textContent = opts.hint;
    } else if (h) { h.remove(); }
  }
  function apply() {
    var r = document.documentElement;
    r.classList.toggle("slr-styled", !!opts.styled);
    ["workspace", "dashboard", "library", "focus"].forEach(function (s) {
      r.classList.toggle("slr-layout-" + s, opts.layout === s);
    });
    ["normal", "large", "xlarge"].forEach(function (s) { r.classList.toggle("slr-size-" + s, opts.size === s); });
    r.classList.toggle("slr-nokeys", !opts.keys);
    r.classList.toggle("slr-noint", !!opts.noint);
    r.classList.toggle("slr-scroll", !!opts.scroll);
    fix();
  }
  window.SLRB = { setup: function (o) { for (var k in o) opts[k] = o[k]; apply(); } };
  new MutationObserver(fix).observe(document.documentElement, { childList: true, subtree: true });
  apply();
})();
