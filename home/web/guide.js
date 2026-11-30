/* סדר לימוד 2 – the home screen: the tour (each step lights up a part of the screen and
   explains it) and the hover tips (the page's title="" texts, in the add-on's own style). */
(function () {
  "use strict";
  var S = window.SL2;
  if (!S || S._guide) return;
  S._guide = true;

  var TOUR = [
    { sel: "[data-act=study-all]", title: "לימוד יומי",
      text: "כל מה שמחכה לך היום, מכל החפיסות, בלחיצה אחת. המספר אומר כמה שאלות ממתינות." },
    { sel: "#sl2 .side", title: "החפיסות והספרים",
      text: "לחיצה על חפיסה פותחת את הדף שלה. \"שאלות\" מראה את השאלות עצמן, ＋ מוסיף שאלה. " +
            "\"ספרים\" מחליף לעץ הספרים – כל שאלה במקום שלה." },
    { sel: "[data-act=add]", title: "שאלה חדשה",
      text: "הוספה ככרטיס: כותבים שאלה ותשובה, והמקום בספר מזוהה לבד. יש גם הוספה מהירה מרשימה." },
    { sel: "[data-act=exams]", title: "מבחן ותרגול",
      text: "מבחן על חפיסה, מקום או תגית, או תרגול עד שהכול ידוע. לא משנה את לוח החזרות." },
    { sel: "[data-act=look]", title: "מראה",
      text: "שקט, בור סוד, קלף או כהה – לכל התוסף." },
    { sel: "#sl2-main", title: "הסקירה",
      text: "היעד היומי, הרצף, הלוח העברי ומה שממתין היום. בתפריט \"סדר לימוד\" שלמעלה יש עוד: " +
            "התזמון שלי, חופשות, הגדרות. בהצלחה בלימוד!" }
  ];
  var tourAt = -1;
  function tourEnd() {
    tourAt = -1;
    ["sl2-tour", "sl2-tour-hole"].forEach(function (id) { var x = document.getElementById(id); if (x) x.remove(); });
  }
  function tourShow(i) {
    var steps = TOUR.filter(function (st) { return document.querySelector(st.sel); });
    if (i < 0 || i >= steps.length) { tourEnd(); return; }
    tourAt = i;
    var st = steps[i], target = document.querySelector(st.sel), r = target.getBoundingClientRect();
    var hole = document.getElementById("sl2-tour-hole") || document.body.appendChild(Object.assign(document.createElement("div"), { id: "sl2-tour-hole" }));
    var pad = 6;
    hole.style.cssText = "top:" + (r.top - pad) + "px;left:" + (r.left - pad) + "px;width:" + (r.width + 2 * pad) +
      "px;height:" + (r.height + 2 * pad) + "px";
    var box = document.getElementById("sl2-tour");
    if (!box) { box = document.createElement("div"); box.id = "sl2-tour"; document.body.appendChild(box); }
    box.innerHTML = "<b>" + st.title + "</b><p>" + st.text + "</p><div class=\"tbar\"><span>" + (i + 1) + " / " + steps.length +
      "</span><span class=\"grow\"></span>" + (i ? "<button data-t=\"prev\">הקודם</button>" : "") +
      "<button data-t=\"skip\">דילוג</button><button data-t=\"next\" class=\"go\">" + (i + 1 < steps.length ? "הבא" : "סיום") + "</button></div>";
    var bw = 340, top = r.bottom + 14;
    if (top + 190 > window.innerHeight) top = Math.max(10, r.top - 190);
    if (r.height > window.innerHeight * 0.6) top = Math.min(window.innerHeight - 200, r.top + 40);
    var left = Math.min(Math.max(10, r.right - bw), window.innerWidth - bw - 10);
    box.style.cssText = "top:" + top + "px;left:" + left + "px;width:" + bw + "px";
  }
  document.addEventListener("click", function (e) {
    var b = e.target.closest && e.target.closest("#sl2-tour [data-t]"); if (!b) return;
    var t = b.dataset.t;
    if (t === "next") tourShow(tourAt + 1); else if (t === "prev") tourShow(tourAt - 1); else tourEnd();
  });
  document.addEventListener("keydown", function (e) {
    if (tourAt < 0) return;
    if (e.key === "Escape") tourEnd();
    else if (e.key === "ArrowLeft" || e.key === "Enter") tourShow(tourAt + 1);
    else if (e.key === "ArrowRight") tourShow(tourAt - 1);
    else return;
    e.preventDefault(); e.stopPropagation();
  }, true);
  window.addEventListener("resize", function () { if (tourAt >= 0) tourShow(tourAt); });

  /* hover tips: the page's title="" texts, shown in the add-on's own style */
  var tipTimer = null;
  function tipHide() { clearTimeout(tipTimer); var t = document.getElementById("sl2-tip"); if (t) t.remove(); }
  document.addEventListener("mouseover", function (e) {
    var el = e.target.closest && e.target.closest("#sl2 [title], #sl2 [data-tip]");
    if (!el) return;
    if (el.hasAttribute("title")) { el.dataset.tip = el.getAttribute("title"); el.removeAttribute("title"); }
    tipHide();
    tipTimer = setTimeout(function () {
      if (!document.body.contains(el) || tourAt >= 0) return;
      var r = el.getBoundingClientRect(), tip = document.createElement("div");
      tip.id = "sl2-tip"; tip.textContent = el.dataset.tip; document.body.appendChild(tip);
      var w = tip.offsetWidth, top = r.bottom + 8;
      if (top + tip.offsetHeight > window.innerHeight - 6) top = r.top - tip.offsetHeight - 8;
      tip.style.top = top + "px";
      tip.style.left = Math.min(Math.max(6, r.left + r.width / 2 - w / 2), window.innerWidth - w - 6) + "px";
    }, 450);
  });
  document.addEventListener("mouseout", function (e) {
    var el = e.target.closest && e.target.closest("#sl2 [data-tip]");
    if (el && !el.contains(e.relatedTarget)) tipHide();
  });
  document.addEventListener("mousedown", tipHide, true);
  document.addEventListener("scroll", tipHide, true);

  S.tour = function () { tipHide(); tourShow(0); };
  S.tourEnd = tourEnd;
  S.tourStep = function () { return tourAt; };
})();
