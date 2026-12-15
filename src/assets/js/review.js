/* Ekip inceleme kopyası · yorum araçları
   Yalnızca `python3 build.py --review` derlemesinde sayfaya eklenir. Sayfa claude.ai'de
   açıldığında ekip üyeleri yorumlarını claude.ai'nin kendi yorum kutusuna yazar; yorumları
   claude.ai saklar ve gösterir. Bu betik yorum okumaz, listelemez, kendisi yorum göndermez.
   - Anlamlı blokları yorum hedefi yapar (data-comment-target): tıklanan blok yoruma bağlanır
   - "Yorum bırak": sayfada tıklanan yere claude.ai'nin yorum kutusunu açar
   - Onay bekleyen metinleri göster/gizle
   Metin seçince çıkan "Yorum yap" düğmesi claude.ai'nin kendisinindir. */
(() => {
  "use strict";
  const d = document, h = d.documentElement;
  const UI = "[data-uncommentable]";

  /* Yorum hedefleri: bu blokların içinde nereye tıklanırsa tıklansın yorum bloğa bağlanır */
  const TARGETS = [
    ".onay", ".card", ".step", ".faq-item", ".chip", ".phone", ".qr-card", ".qr-panel", ".browser",
    ".material", ".toc", ".crumbs", ".cta-box", ".callout", ".badge", ".sticky-cta", ".features > li",
    ".checks > li", ".mini-steps > li", ".ticks > li", ".docs > div", ".footer-nav", ".footer-meta",
    ".brand", ".main-nav", ".eyebrow", ".note", ".btn", ".share", ".link-arrow", ".basla-qr", ".inapp-note"
  ].join(",");
  // Hedef dışındaki tıklamalarda en yakın metin öğesi, o da yoksa bölüm kullanılır.
  const FINE = "h1,h2,h3,h4,p,li,dt,dd,summary,figcaption,blockquote,img,a,button,label";
  const AREA = "section,article,aside,header,footer,figure,nav,main";
  d.querySelectorAll(TARGETS).forEach((el) => {
    if (!el.closest(UI)) el.setAttribute("data-comment-target", "");
  });

  /* Onay bekleyen metinler: incelemede varsayılan olarak görünür */
  const sw = d.querySelector("[data-rv-onay]");
  const gated = d.querySelectorAll(".onay");
  const setGated = (show) => {
    h.classList.toggle("inceleme", show);
    gated.forEach((el) => { el.hidden = !show; });
    if (sw) sw.setAttribute("aria-checked", String(show));
  };
  if (sw && gated.length) {
    sw.hidden = false;
    sw.querySelector("[data-rv-count]").textContent = gated.length;
    sw.addEventListener("click", () => setGated(sw.getAttribute("aria-checked") !== "true"));
  }
  setGated(true);

  /* Araç öğeleri */
  const ICON = '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 11.5a7.5 7.5 0 0 1-10.9 6.7L4 19.5l1.3-4.6A7.5 7.5 0 1 1 20 11.5z"/><path d="M12 8.5v6M9 11.5h6"/></svg>';
  const make = (tag, cls, markup) => {
    const el = d.createElement(tag);
    el.className = cls;
    el.hidden = true;
    el.setAttribute("data-uncommentable", "");
    if (markup) el.innerHTML = markup;
    d.body.appendChild(el);
    return el;
  };
  const fab = make("button", "rv-fab", ICON + "<span>Yorum bırak</span>");
  const hint = make("p", "rv-hint", "Yorumlamak istediğin yere tıkla. Vazgeçmek için <kbd>Esc</kbd>");
  const hl = make("div", "rv-hl");
  const toast = make("p", "rv-toast");
  fab.type = "button";
  fab.setAttribute("aria-pressed", "false");
  hint.setAttribute("role", "status");
  toast.setAttribute("role", "status");
  hl.setAttribute("aria-hidden", "true");

  let toastTimer = 0;
  const say = (text, ms) => {
    toast.textContent = text;
    toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { toast.hidden = true; }, ms || 6000);
  };

  /* claude.ai yorum özelliğine bağlan */
  const status = d.querySelector("[data-rv-status]");
  const setStatus = (state, text) => {
    if (!status) return;
    status.setAttribute("data-state", state);
    status.textContent = text;
  };
  let api = null, told = false;
  const connect = (c) => {
    api = c || null;
    fab.hidden = !api;
    if (api) {
      setStatus("ready", "Yorum bırakabilirsin");
    } else {
      setPicking(false);
      setStatus("off", "Yorum düğmeleri bu görünümde çalışmıyor. Sayfayı claude.ai'de, kuruluş hesabınla aç.");
    }
  };

  const compose = (target) => {
    if (!api) return;
    api.openComposer(target).then((r) => {
      if (!r || !r.opened) {
        say("Yorum kutusu açılamadı. Yarım kalmış bir yorum varsa önce onu gönder ya da kapat.");
      } else if (!told) {
        // claude.ai yorum kutusunu açınca yorum moduna geçer; bu modda bağlantılar çalışmaz.
        told = true;
        say("Yorum modu açık. Sayfada gezinmeye dönmek için sağ üstteki mavi yorum simgesine bas.", 9000);
      }
    }, (err) => {
      const code = (err && err.code) || "";
      if (/^(unavailable|not_granted|capability_disabled|capability_removed)$/.test(code)) {
        connect(null);
        say("Yorum bu görünümde kullanılamıyor.");
      } else {
        say("Yorum kutusu açılamadı. Bir kez daha dene.");
      }
    });
  };

  /* "Yorum bırak": tıklanan yere yorum kutusu aç */
  let picking = false, hovered = null;
  const targetOf = (node) => {
    const el = node && (node.nodeType === 1 ? node : node.parentElement);
    if (!el || el.closest(UI)) return null;
    return el.closest("[data-comment-target]") || el.closest(FINE) || el.closest(AREA);
  };
  const outline = (el) => {
    hovered = el;
    if (!el) { hl.hidden = true; return; }
    const r = el.getBoundingClientRect();
    hl.style.top = r.top - 4 + "px";
    hl.style.left = r.left - 4 + "px";
    hl.style.width = r.width + 8 + "px";
    hl.style.height = r.height + 8 + "px";
    hl.hidden = false;
  };
  function setPicking(on) {
    picking = on;
    d.body.classList.toggle("rv-picking", on);
    fab.setAttribute("aria-pressed", String(on));
    fab.querySelector("span").textContent = on ? "Vazgeç" : "Yorum bırak";
    hint.hidden = !on;
    if (!on) outline(null);
  }
  fab.addEventListener("click", () => setPicking(!picking));
  d.addEventListener("mouseover", (e) => { if (picking) outline(targetOf(e.target)); });
  d.addEventListener("keydown", (e) => { if (e.key === "Escape" && picking) setPicking(false); });
  addEventListener("scroll", () => { if (picking && hovered) outline(hovered); }, { passive: true });
  // Seçim sırasında bağlantılar açılmaz, düğmeler ve SSS kutuları çalışmaz.
  d.addEventListener("click", (e) => {
    if (!picking || e.target.closest(UI)) return;
    e.preventDefault();
    e.stopPropagation();
    const t = targetOf(e.target);
    setPicking(false);
    if (t) compose({ element: t });
  }, true);

  /* claude.ai'nin sayfaya eklediği arayüzü birkaç saniye bekle; yoksa (sayfa claude.ai
     dışında açıldıysa) yorum düğmesi gizli kalır. */
  let tries = 0;
  const start = () => {
    const claude = window.claude;
    if (claude && typeof claude.use === "function") {
      claude.use("comments").then(connect, () => connect(null));
    } else if (++tries < 20) {
      setTimeout(start, 250);
    } else {
      connect(null);
    }
  };
  start();
})();
