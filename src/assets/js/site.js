/* Albert Kilo Yönetimi Programı · site davranışları
   - İndirme bağlantılarına kampanya bilgisini ekler (utm_*, k)
   - Mobilde yapışkan indirme çubuğunu yönetir
   - Paylaşım (Web Share API, yoksa WhatsApp)
   - /basla/ sayfasında akıllı bağlantıya yönlendirir
   - İnceleme modu (?inceleme=1)
   - Olay katmanı: window.dataLayer (analitik yalnızca izin verilirse yüklenir)
   Kişisel veri toplanmaz; tarayıcıya yalnızca çerez tercihi (analitik açıksa) yazılır. */
(function () {
  "use strict";
  var d = document, h = d.documentElement;
  var cfg = {};
  try { cfg = JSON.parse(d.getElementById("site-config").textContent); } catch (e) {}
  var os = h.getAttribute("data-os") || "desktop";
  var mobile = os === "ios" || os === "android";
  var inapp = h.getAttribute("data-inapp") === "1";
  var page = d.body.getAttribute("data-page");
  var q = new URLSearchParams(location.search);

  /* --- Olay katmanı --- */
  window.dataLayer = window.dataLayer || [];
  function track(event, params) {
    var o = { event: event, page: page, os: os };
    for (var k in params) if (params[k]) o[k] = params[k];
    window.dataLayer.push(o);
  }

  /* --- Kampanya bilgisi --- */
  function clean(v) { return (v || "").replace(/[^\w\-.~ ]/g, "").slice(0, 80); }
  var utm = {};
  ["utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"].forEach(function (k) {
    var v = clean(q.get(k)); if (v) utm[k] = v;
  });
  var source = clean(q.get("k"));
  var campaign = utm.utm_campaign || cfg.campaign;
  var channel = utm.utm_source || source || "web";

  function qs(pairs) {
    return pairs.filter(function (p) { return p[1]; })
      .map(function (p) { return p[0] + "=" + encodeURIComponent(p[1]); }).join("&");
  }
  function smartLink(placement) {
    var pairs = [["~channel", channel], ["~campaign", campaign], ["~feature", placement]];
    if (utm.utm_medium) pairs.push(["~tags", utm.utm_medium]);
    Object.keys(utm).forEach(function (k) { pairs.push([k, utm[k]]); });
    if (source) pairs.push(["k", source]);
    return cfg.smart_link + (cfg.smart_link.indexOf("?") < 0 ? "?" : "&") + qs(pairs);
  }
  function storeLink(store, placement) {
    if (store === "google") {
      var ref = qs([["utm_source", channel], ["utm_medium", utm.utm_medium || placement], ["utm_campaign", campaign], ["utm_content", utm.utm_content]]);
      return cfg.google_play + "&referrer=" + encodeURIComponent(ref);
    }
    if (cfg.app_store_pt) {
      return cfg.app_store + "?" + qs([["pt", cfg.app_store_pt], ["ct", (channel + "-" + placement).slice(0, 40)], ["mt", "8"]]);
    }
    return cfg.app_store;
  }

  d.querySelectorAll("a[data-cta]").forEach(function (a) {
    a.href = smartLink(a.getAttribute("data-placement"));
  });
  d.querySelectorAll("a[data-store]").forEach(function (a) {
    var store = a.getAttribute("data-store"), placement = a.getAttribute("data-placement");
    // Mobilde rozetler de akıllı bağlantıya gider: program, uygulama açılınca kullanıcıyı karşılar.
    a.href = mobile && !a.hasAttribute("data-direct") ? smartLink(placement + "-" + store) : storeLink(store, placement);
  });

  /* --- Tıklama olayları --- */
  d.addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest("[data-track]") : null;
    if (!a) return;
    track(a.getAttribute("data-track"), {
      placement: a.getAttribute("data-placement"),
      store: a.getAttribute("data-store") || (a.hasAttribute("data-cta") ? "smart_link" : "")
    });
  });
  d.querySelectorAll("details.faq-item").forEach(function (det) {
    det.addEventListener("toggle", function () {
      if (det.open) track("faq_open", { question: det.querySelector("summary").textContent.trim().slice(0, 80) });
    });
  });

  /* --- Paylaşım --- */
  d.querySelectorAll("[data-share]").forEach(function (a) {
    a.addEventListener("click", function (e) {
      if (!navigator.share || cfg.review) return; // WhatsApp bağlantısı açılır
      e.preventDefault();
      navigator.share({
        title: a.getAttribute("data-share-title"),
        text: a.getAttribute("data-share-text"),
        url: a.getAttribute("data-share-url")
      }).catch(function () {});
    });
  });

  /* --- Yapışkan indirme çubuğu: ilk ekran ve son çağrı görünmezken --- */
  var bar = d.querySelector("[data-sticky]");
  var hero = d.querySelector("[data-hero]"), fin = d.querySelector("[data-final]");
  if (bar && hero && "IntersectionObserver" in window) {
    var heroIn = true, finIn = false;
    var update = function () {
      var show = !heroIn && !finIn;
      bar.classList.toggle("is-visible", show);
      if (show) bar.removeAttribute("inert"); else bar.setAttribute("inert", "");
      d.body.style.paddingBottom = show && getComputedStyle(bar).display !== "none" ? bar.offsetHeight + "px" : "";
    };
    // Hızlı kaydırmada aynı öğe için birden çok kayıt gelebilir; en sonuncusu geçerlidir.
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.target === hero) heroIn = e.isIntersecting; else finIn = e.isIntersecting;
      });
      update();
    });
    io.observe(hero);
    if (fin) io.observe(fin);
  }

  /* --- Onay bekleyen metin yoksa önizleme şeridindeki inceleme bağlantısı gizlenir --- */
  if (!d.querySelector(".onay")) d.querySelectorAll(".preview-bar a.preview-off").forEach(function (a) { a.hidden = true; });

  /* --- İnceleme modu: onay bekleyen metinleri göster, iç bağlantılarda modu koru --- */
  if (h.classList.contains("inceleme")) {
    d.querySelectorAll(".onay[hidden]").forEach(function (el) { el.hidden = false; });
    // Ekip inceleme kopyasında (claude.ai) mod sayfaya gömülüdür; bağlantılara eklenmez.
    if (!cfg.review) d.querySelectorAll("a[href]").forEach(function (a) {
      var u = new URL(a.getAttribute("href"), location.href);
      if (u.origin !== location.origin || a.closest(".preview-bar")) return;
      if (u.pathname === location.pathname && u.hash && !a.getAttribute("href").replace(/^#.*/, "")) return;
      u.searchParams.set("inceleme", "1");
      a.href = u.pathname + u.search + u.hash;
    });
  }
  d.querySelectorAll(".preview-bar a").forEach(function (a) {
    var u = new URL(location.href);
    if (h.classList.contains("inceleme")) u.searchParams.delete("inceleme"); else u.searchParams.set("inceleme", "1");
    a.href = u.pathname + u.search + u.hash;
  });

  /* --- Ekran turu: ekranlar sırayla değişir; görünür değilken, fare üstündeyken ya da
         odak içindeyken bekler; hareketi azalt tercihinde kendiliğinden başlamaz --- */
  d.querySelectorAll("[data-tour]").forEach(function (tour) {
    var shots = tour.querySelectorAll(".tour-shot"), tabs = tour.querySelectorAll("[data-tour-tab]");
    var toggle = tour.querySelector("[data-tour-toggle]"), nav = tour.querySelector("[data-tour-nav]");
    if (!nav || !toggle || shots.length < 2 || shots.length !== tabs.length) return;
    var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    var i = 0, stopped = !!reduce, visible = !("IntersectionObserver" in window), held = 0;
    var items = Array.prototype.map.call(d.querySelectorAll("[data-tour-to]"), function (li) {
      return { el: li, idx: li.getAttribute("data-tour-to").split(" ").map(Number) };
    });
    function render() {
      items.forEach(function (it) { it.el.classList.toggle("is-active", it.idx.indexOf(i) >= 0); });
      shots.forEach(function (s, k) {
        s.classList.toggle("is-on", k === i);
        if (k === i) s.removeAttribute("aria-hidden"); else s.setAttribute("aria-hidden", "true");
      });
      tabs.forEach(function (t, k) { t.setAttribute("aria-pressed", k === i ? "true" : "false"); });
    }
    function state() {
      var playing = !stopped && visible;
      tour.classList.toggle("is-playing", playing);
      tour.classList.toggle("is-held", playing && held > 0);
      tour.classList.toggle("is-stopped", stopped);
      toggle.setAttribute("aria-label", stopped ? "Ekranları sırayla göster" : "Otomatik geçişi durdur");
    }
    function go(k) {
      i = (k + shots.length) % shots.length;
      render();
      tour.classList.remove("is-playing");
      void tour.offsetWidth; // ilerleme çubuğunu baştan başlat
      state();
    }
    function hold(n) { held = Math.max(0, held + n); state(); }
    tabs.forEach(function (t, k) { t.addEventListener("click", function () { go(k); }); });
    toggle.addEventListener("click", function () { stopped = !stopped; state(); });
    tour.addEventListener("animationend", function (e) { if (e.animationName === "tour-bar") go(i + 1); });
    tour.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") hold(1); });
    tour.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") hold(-1); });
    tour.addEventListener("focusin", function () { hold(1); });
    tour.addEventListener("focusout", function () { hold(-1); });
    if (!visible) new IntersectionObserver(function (es) {
      visible = es[es.length - 1].isIntersecting; state();
    }, { threshold: 0.45 }).observe(tour);
    /* Özellik listesinde fareyle bir maddenin üstüne gelince ilgili ekran gösterilir */
    items.forEach(function (it) {
      it.el.addEventListener("pointerenter", function (e) {
        if (e.pointerType !== "mouse") return;
        if (it.idx.indexOf(i) < 0) go(it.idx[0]);
        hold(1);
      });
      it.el.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") hold(-1); });
    });
    nav.hidden = false;
    render(); state();
  });

  /* --- /basla/: mobilde akıllı bağlantıya geç; uygulama içi tarayıcıda butonlar kalır --- */
  if (page === "basla" && mobile && !inapp && !q.has("kal") && !cfg.review) {
    track("basla_redirect", { placement: "basla" });
    location.replace(smartLink("basla-otomatik"));
  }

  /* --- Çerez bildirimi (yalnızca analitik açıksa) --- */
  if (cfg.analytics && cfg.analytics.enabled) {
    var KEY = "albert-cerez-tercihi", box = d.getElementById("cerez"), choice = null;
    try { choice = localStorage.getItem(KEY); } catch (e) {}
    var load = function () {
      if (!cfg.analytics.script_src || d.querySelector("script[data-analytics]")) return;
      var s = d.createElement("script"); s.src = cfg.analytics.script_src; s.defer = true; s.setAttribute("data-analytics", "");
      d.head.appendChild(s);
    };
    if (choice === "kabul") load(); else if (!choice && box) box.hidden = false;
    if (box) box.addEventListener("click", function (e) {
      var b = e.target.closest("[data-consent]"); if (!b) return;
      var v = b.getAttribute("data-consent");
      try { localStorage.setItem(KEY, v); } catch (err) {}
      box.hidden = true;
      if (v === "kabul") load();
    });
    d.querySelectorAll("[data-consent-open]").forEach(function (b) {
      b.addEventListener("click", function () { if (box) box.hidden = false; });
    });
  }
})();
