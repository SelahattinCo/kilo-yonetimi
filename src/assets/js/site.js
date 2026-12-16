/* Albert Kilo Yönetimi Programı · site davranışları
   - İndirme bağlantılarına kampanya bilgisini ekler (utm_*, k)
   - Mobilde yapışkan indirme çubuğunu yönetir
   - Paylaşım (Web Share API, yoksa WhatsApp)
   - /basla/ sayfasında akıllı bağlantıya yönlendirir
   - İnceleme modu (?inceleme=1)
   - Özellik oynatıcısı ve kaydırınca belirme (hareketi azalt tercihine uyar)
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

  var reduce = !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
  var canMatch = function (el, sel) { try { return el.matches(sel); } catch (e) { return false; } };

  /* --- Özellik oynatıcısı: tanıtım videosunun sahne dili. Her özellik bir sahnedir; telefonda
         ekranlar sırayla değişir, dokunma halkası bir sonraki ekranı haber verir. Görünür değilken
         durur. Klavye odağı ya da fare sekmelerin üstündeyken sahne bitince bir sonrakine geçmez.
         Hareketi azalt tercihinde kendiliğinden ilerlemez; seçilen sahne bir kez, halkasız oynar. --- */
  d.querySelectorAll("[data-player]").forEach(function (pl) {
    var scenes = Array.prototype.slice.call(pl.querySelectorAll("[data-scene]"));
    var tabs = Array.prototype.slice.call(pl.querySelectorAll("[data-player-tab]"));
    var toggle = pl.querySelector("[data-player-toggle]"), nav = pl.querySelector("[data-player-nav]");
    var stage = pl.querySelector(".player-stage"), tap = pl.querySelector(".tap"), flash = pl.querySelector(".flash");
    var bars = pl.querySelectorAll(".scene-bar i"), shots = {};
    pl.querySelectorAll("[data-shot]").forEach(function (im) { shots[im.getAttribute("data-shot")] = im; });
    if (!scenes.length || scenes.length !== tabs.length || !toggle || !nav || !stage) return;
    var plan;
    try {
      plan = scenes.map(function (sc) {
        var t = 0;
        var steps = JSON.parse(sc.getAttribute("data-steps")).map(function (st, k, all) {
          var ms = st.ms || (k === all.length - 1 ? 2600 : 1900);
          var o = { s: st.s, at: t, ms: ms, tap: st.tap, light: !!st.light, flash: !!st.flash };
          t += ms;
          return o;
        });
        return { steps: steps, total: t, bars: (sc.getAttribute("data-bars") || "").split(" ").map(Number) };
      });
    } catch (e) { return; }
    var cur = 0, step = -1, tapped = -1, elapsed = 0, last = 0, raf = 0;
    var auto = !reduce, once = false, held = 0, seen = false;
    var visible = !("IntersectionObserver" in window);

    function show(slug) {
      Object.keys(shots).forEach(function (k) {
        var on = k === slug;
        shots[k].classList.toggle("is-on", on);
        if (on) shots[k].removeAttribute("aria-hidden"); else shots[k].setAttribute("aria-hidden", "true");
      });
    }
    function replay(el, cls) {
      if (!el || reduce) return;
      el.classList.remove(cls);
      void el.offsetWidth; // animasyonu baştan başlat
      el.classList.add(cls);
    }
    function scene(n) {
      cur = (n + scenes.length) % scenes.length;
      step = -1; tapped = -1; elapsed = 0;
      scenes.forEach(function (sc) { sc.classList.remove("is-on"); });
      void pl.offsetWidth;
      scenes[cur].classList.add("is-on");
      tabs.forEach(function (t, k) { t.setAttribute("aria-pressed", k === cur ? "true" : "false"); });
      plan[cur].bars.forEach(function (v, k) { if (bars[k] && v >= 0) bars[k].style.height = v + "%"; });
      frame(0);
    }
    function frame(dt) {
      var p = plan[cur];
      elapsed = Math.min(p.total, elapsed + dt);
      var k = 0;
      while (k < p.steps.length - 1 && elapsed >= p.steps[k + 1].at) k++;
      if (k !== step) {
        step = k;
        show(p.steps[k].s);
        if (p.steps[k].flash) replay(flash, "is-on");
      }
      var st = p.steps[step];
      if (st.tap && tapped !== step && elapsed >= st.at + st.ms - 950) {
        tapped = step;
        if (tap && !reduce) {
          tap.style.left = st.tap[0] + "%";
          tap.style.top = st.tap[1] + "%";
          tap.classList.toggle("is-light", st.light);
          replay(tap, "is-on");
        }
      }
      tabs.forEach(function (t, j) {
        var b = t.querySelector(".tab-bar span");
        if (b) b.style.transform = "scaleX(" + (j === cur ? elapsed / p.total : 0) + ")";
      });
      if (elapsed >= p.total) {
        once = false;
        if (auto && !held) scene(cur + 1);
      }
    }
    function running() {
      if (!visible) return false;
      if (elapsed < plan[cur].total) return auto || once;
      return auto && !held;
    }
    function tick(now) {
      raf = 0;
      if (!running()) return;
      // Gerçek zamana göre ilerler; sekme uzun süre arka planda kaldıysa en çok 1 sn atlar.
      frame(last ? Math.min(now - last, 1000) : 0);
      last = now;
      raf = requestAnimationFrame(tick);
    }
    function state() {
      pl.classList.toggle("is-stopped", !auto);
      toggle.setAttribute("aria-label", auto ? "Otomatik geçişi durdur" : "Özellikleri sırayla göster");
      if (running() && !raf) { last = 0; raf = requestAnimationFrame(tick); }
    }
    function hold(n) { held = Math.max(0, held + n); state(); }
    tabs.forEach(function (t, k) {
      t.addEventListener("click", function () { scene(k); once = !auto; state(); });
    });
    toggle.addEventListener("click", function () { auto = !auto; once = false; state(); });
    // Yalnızca klavye odağı bekletir; fareyle tıklanan sekme sahnesini oynatır.
    pl.addEventListener("focusin", function (e) {
      if (canMatch(e.target, ":focus-visible")) { e.target.setAttribute("data-held", ""); hold(1); }
    });
    pl.addEventListener("focusout", function (e) {
      if (e.target.hasAttribute("data-held")) { e.target.removeAttribute("data-held"); hold(-1); }
    });
    nav.addEventListener("pointerenter", function (e) { if (e.pointerType === "mouse") hold(1); });
    nav.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") hold(-1); });
    if (!visible) new IntersectionObserver(function (es) {
      visible = es[es.length - 1].isIntersecting;
      // İlk görünüşte sahne baştan başlar; başlık girişi ziyaretçinin gözü önünde olur.
      if (visible && !seen) { seen = true; scene(cur); }
      state();
    }, { threshold: 0.4 }).observe(stage);
    nav.hidden = false;
    pl.classList.add("is-ready");
    scene(0);
    state();
  });

  /* --- Kaydırınca belirme: hareket kitindeki giriş (24 px yukarıdan, 600 ms, 120 ms kademe).
         İlk ekranda görünenler beklemez; hareketi azalt tercihinde hiç uygulanmaz. --- */
  var reveal = d.querySelectorAll("[data-reveal]");
  if (reveal.length && !reduce && "IntersectionObserver" in window) {
    var rio = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        rio.unobserve(e.target);
        e.target.classList.add("is-in");
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    reveal.forEach(function (el) {
      if (el.getBoundingClientRect().top < window.innerHeight) return;
      var i = parseInt(el.getAttribute("data-reveal"), 10);
      if (i > 0) el.style.transitionDelay = Math.min(i, 5) * 120 + "ms";
      el.classList.add("reveal");
      el.addEventListener("transitionend", function done(ev) {
        if (ev.target !== el || ev.propertyName !== "opacity") return;
        el.removeEventListener("transitionend", done);
        el.classList.remove("reveal", "is-in");
        el.style.transitionDelay = "";
      });
      rio.observe(el);
    });
  }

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
