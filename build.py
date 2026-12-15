#!/usr/bin/env python3
"""Albert Kilo Yönetimi Programı sitesini derler ve denetler.

    python3 build.py                  # site.toml'daki moda göre _site/ üretir
    python3 build.py --mode production
    python3 build.py --site-url https://albert.health/tr/kilo-yonetimi
    python3 build.py --review         # ekip inceleme kopyası: _review/ (claude.ai'de yorumlanır)

Gerekenler: Python 3.11+, jinja2, segno (requirements.txt).
Denetim (lint) başarısız olursa betik hata koduyla çıkar ve yayın yapılmaz.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import hashlib
import html
import json
import re
import shutil
import sys
import tomllib
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

import segno
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "_site"
CAMPAIGN = "kilo-yonetimi"

LANDING_HERO = {
    "eyebrow": "Albert Kilo Yönetimi Programı · Ücretsiz",
    "h1": "Kilo yönetimi sürecini tek uygulamada takip et",
}
SHARE_TEXT = ("Albert Kilo Yönetimi Programı: kilo takibi, tedavi hatırlatmaları ve "
              "doktorla paylaşım tek uygulamada, ücretsiz.")

PAGES = [
    dict(slug="ana-sayfa", template="index.html", out="index.html", sitemap=True,
         title="Albert Kilo Yönetimi Programı | Ücretsiz Takip Uygulaması",
         description="Kilonu ve ilerlemeni kaydet, tedavi hatırlatmalarını kur, dilersen verilerini kendi doktorunla paylaş. Ücretsiz; iPhone ve Android'de.",
         og_title="Albert Kilo Yönetimi Programı",
         og_description="Kilo takibi, tedavi hatırlatmaları ve doktorunla paylaşım tek uygulamada. Ücretsiz.",
         smart_banner=True, share_k="paylasim"),
    dict(slug="doktorlar-icin", template="doktorlar-icin.html", out="doktorlar-icin/index.html", sitemap=True,
         title="Doktorlar için | Albert Kilo Yönetimi Programı",
         description="Hastalarınız kilo yönetimi sürecindeki verilerini sizinle paylaşabilir. Albert Kilo Yönetimi Programı hastalar için ücretsizdir.",
         share_k="hekim-paylasim", crumb="Doktorlar için"),
    dict(slug="program-hakkinda", template="program-hakkinda.html", out="program-hakkinda/index.html", sitemap=True,
         title="Program hakkında | Albert Kilo Yönetimi Programı",
         description="Albert Kilo Yönetimi Programı; kilo ve ilerleme takibi, hatırlatmalar ve isteğe bağlı doktorla paylaşım sunan ücretsiz bir uygulama programıdır.",
         crumb="Program hakkında"),
    dict(slug="basla", template="basla.html", out="basla/index.html", noindex=True,
         title="Albert'i telefonuna indir | Albert Kilo Yönetimi Programı",
         description="Albert Kilo Yönetimi Programı ücretsizdir. Uygulamayı App Store ya da Google Play'den indir, programa davet kodu olmadan katıl."),
    dict(slug="404", template="404.html", out="404.html", noindex=True, absolute_root=True,
         title="Sayfa bulunamadı | Albert Kilo Yönetimi Programı",
         description="Aradığın sayfa bulunamadı. Albert Kilo Yönetimi Programı ana sayfasından devam edebilirsin."),
]

# Ekip inceleme kopyası (--review): üst şeritteki sayfa adları ve kısa açıklamaları.
REVIEW_PAGES = {
    "index.html": ("Ana sayfa", "Reklamların ve paylaşım bağlantılarının açtığı ana tanıtım sayfası."),
    "doktorlar-icin/index.html": ("Doktorlar için", "Hekimlere yönelik tanıtım sayfası; QR kartı ve afiş materyali burada."),
    "program-hakkinda/index.html": ("Program hakkında", "Programı kimin geliştirdiğini, ne yapıp ne yapmadığını anlatan bilgi sayfası."),
    "basla/index.html": ("İndirme sayfası", "QR kodların ve paylaşım bağlantılarının açtığı sayfa. Telefonda ziyaretçiyi doğrudan uygulamaya ya da mağazaya geçirir; incelemede bu geçiş kapalı."),
    "404.html": ("404 sayfası", "Var olmayan bir adres açıldığında görünen sayfa."),
}
REVIEW_VARIANT_NOTE = "Reklam testleri için başlık çeşidi; ana sayfadan farkı yalnızca üstteki başlık: “{h1}”."
REVIEW_SEARCH = ("Albert Kilo Yönetimi Programı tanıtım sitesinin ekip inceleme kopyası: ana sayfa, doktorlar için, "
                 "program hakkında ve indirme sayfaları gezilebilir. Ekip üyeleri bir metni seçerek ya da sayfada bir "
                 "yere tıklayarak yorum bırakır; onay bekleyen metinler sarı çerçeveyle görünür. Açık zeminli, lacivert "
                 "ve mavi tonlarında bir mobil uygulama tanıtım sitesi (landing page taslağı).")

# Dil rehberi ve uyum kuralları: yayımlanan hiçbir sayfada geçmemeli.
BANNED = [
    (r"mounjaro|ozempic|wegovy|saxenda|zepbound|rybelsus|victoza|trulicity", "ilaç adı"),
    (r"semaglutid\w*|tirzepatid\w*|liraglutid\w*|dulaglutid\w*|orlistat|\bglp[- ]?1\b|\bagonist\w*", "ilaç grubu"),
    (r"\biğne\w*|\benjeksiyon\w*|\bşırınga\w*|\bkalem\w*|\bdoz\w*", "uygulama şekli / doz"),
    (r"\bobez\b|şişman\w*|\bmorbid\w*|\bkilolu\w*", "damgalayıcı dil"),
    (r"zayıfla\w*|kilo verdir\w*|kilo kayb\w*|garanti\w*|kesin sonuç|eriyip|kurtul\w*|\byok et\w*|\bsavaş\w*|mücadele\w*", "sonuç vaadi"),
    (r"\d+\s*(gün|hafta|ay)(de|da|te|ta)\s*\d+\s*kilo", "süreye bağlı vaat"),
    (r"albert doktoru|doktor albert'te|uzman ekibimiz|doktorlarımız", "Albert doktor sağlıyor izlenimi"),
    (r"gg\.aa\.yyyy|\btodo\b|lorem ipsum|\[[^\]\n]{2,40}\]", "yer tutucu"),
]


# --------------------------------------------------------------------------- yardımcılar

def load_config(args) -> dict:
    cfg = tomllib.loads((ROOT / "site.toml").read_text(encoding="utf-8"))
    if args.mode:
        cfg["mode"] = args.mode
    if args.site_url:
        cfg["site_url"] = args.site_url
    cfg["site_url"] = cfg["site_url"].rstrip("/")
    if cfg["mode"] not in ("preview", "production"):
        sys.exit("site.toml: mode 'preview' ya da 'production' olmalı")
    return cfg


def sha256_b64(text: str) -> str:
    return base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode()


def minify_css(css: str) -> str:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{};,>])\s*", r"\1", css)
    css = css.replace(";}", "}")
    return css.strip()


def minify_js(js: str) -> str:
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    return "\n".join(line.strip() for line in js.splitlines() if line.strip())


def safe_json(obj) -> Markup:
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return Markup(text.replace("</", "<\\/"))


def explicit_index(text: str) -> str:
    """Klasöre giden iç bağlantıları index.html'e çevirir (claude.ai dosyaları klasör adıyla açmaz)."""
    def fix(m: re.Match) -> str:
        url = m.group(1)
        if not url or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#|\?)", url, re.I):
            return m.group(0)
        path, sep, frag = url.partition("#")
        if path.endswith("/"):
            path += "index.html"
        elif path in (".", ".."):
            path += "/index.html"
        return f'href="{path}{sep}{frag}"'
    return re.sub(r'\bhref="([^"]*)"', fix, text)


def tidy_html(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line.strip()) + "\n"


# --------------------------------------------------------------------------- derleme

def build(cfg: dict) -> list[Path]:
    production = cfg["mode"] == "production"
    review = bool(cfg.get("review"))
    site = cfg["site_url"]
    base_path = urllib.parse.urlparse(site).path.rstrip("/") + "/"
    links = cfg["links"]

    if cfg.get("last_updated"):
        d, m, y = cfg["last_updated"].split(".")
        updated = dt.date(int(y), int(m), int(d))
    else:
        updated = dt.date.today()

    sss = tomllib.loads((SRC / "content" / "sss.toml").read_text(encoding="utf-8"))["sss"]
    for item in sss:
        item.setdefault("onay", "")
        item.setdefault("open", False)

    css_src = (SRC / "assets" / "css" / "site.css").read_text(encoding="utf-8")
    head_js = minify_js((SRC / "assets" / "js" / "head.js").read_text(encoding="utf-8"))
    site_js = (SRC / "assets" / "js" / "site.js").read_text(encoding="utf-8")
    asset_version = hashlib.sha256((site_js + css_src).encode()).hexdigest()[:10]

    analytics = cfg.get("analytics", {})
    client_config = {
        "smart_link": links["smart_link"],
        "app_store": links["app_store"],
        "app_store_pt": links.get("app_store_pt", ""),
        "google_play": links["google_play"],
        "campaign": CAMPAIGN,
        "analytics": {"enabled": bool(analytics.get("enabled")), "script_src": analytics.get("script_src", "")},
    }
    if review:
        client_config["review"] = True

    def abs_url(path: str = "") -> str:
        return f"{site}/{path}"

    def smart_link(placement: str) -> str:
        q = f"~channel=web&~campaign={CAMPAIGN}&~feature={urllib.parse.quote(placement)}"
        return links["smart_link"] + ("&" if "?" in links["smart_link"] else "?") + q

    def store_url(store: str, placement: str) -> str:
        if store == "google":
            ref = urllib.parse.urlencode({"utm_source": "web", "utm_medium": placement, "utm_campaign": CAMPAIGN})
            return links["google_play"] + "&referrer=" + urllib.parse.quote(ref, safe="")
        if links.get("app_store_pt"):
            return links["app_store"] + "?" + urllib.parse.urlencode(
                {"pt": links["app_store_pt"], "ct": f"web-{placement}"[:40], "mt": "8"})
        return links["app_store"]

    def share_for(k: str) -> dict:
        url = f"{site}/basla/?k={k}"
        return {"url": url, "text": SHARE_TEXT,
                "whatsapp": "https://wa.me/?text=" + urllib.parse.quote(f"{SHARE_TEXT} {url}")}

    script_src = ["'self'", f"'sha256-{sha256_b64(head_js)}'"]
    connect_src = ["'self'"]
    if analytics.get("enabled") and analytics.get("script_src"):
        script_src.append(urllib.parse.urlparse(analytics["script_src"]).scheme + "://" +
                          urllib.parse.urlparse(analytics["script_src"]).netloc)
        if analytics.get("connect_src"):
            connect_src.append(analytics["connect_src"])

    env = Environment(
        loader=FileSystemLoader(SRC / "templates"),
        autoescape=select_autoescape(["html"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals.update(smart_link=smart_link, store_url=store_url, abs_url=abs_url)

    # Sayfa listesi: sabit sayfalar + reklam testleri için başlık çeşitleri
    pages = [dict(p) for p in PAGES]
    landing = pages[0]
    for var in cfg.get("variants", []):
        if not var.get("enabled", True):
            continue
        pages.append(dict(landing, slug="ana-sayfa", out=f"v/{var['key']}/index.html", noindex=True,
                          sitemap=False, canonical_to="index.html", variant=var["key"],
                          hero={"eyebrow": var["eyebrow"], "h1": var["h1"]}))

    review_pages = []
    for p in [p for p in pages if p["out"] != "404.html"] + [p for p in pages if p["out"] == "404.html"]:
        if p.get("variant"):
            label = f"Başlık testi {p['variant'].upper()}"
            note = REVIEW_VARIANT_NOTE.format(h1=p["hero"]["h1"])
        else:
            label, note = REVIEW_PAGES[p["out"]]
        review_pages.append({"out": p["out"], "label": label, "note": note})

    org = {
        "@type": "Organization", "@id": abs_url("#albert"),
        "name": "Albert Health", "alternateName": "Albert", "legalName": cfg["company"]["legal_name"],
        "url": links["company"], "email": cfg["company"]["email"],
        "logo": abs_url("assets/img/apple-touch-icon.png"),
        "address": {"@type": "PostalAddress", "streetAddress": cfg["company"]["address"].split(",")[0],
                    "addressLocality": "Ataşehir", "addressRegion": "İstanbul", "addressCountry": "TR"},
    }
    app = {
        "@type": "MobileApplication", "@id": abs_url("#uygulama"),
        "name": cfg["program"]["app_name"], "description": cfg["program"]["definition"],
        "operatingSystem": "iOS, Android", "applicationCategory": "HealthApplication",
        "inLanguage": "tr", "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TRY"},
        "publisher": {"@id": org["@id"]},
        "sameAs": [links["app_store"], links["google_play"].split("&")[0]],
    }

    OUT.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for page in pages:
        depth = page["out"].count("/")
        root = base_path if page.get("absolute_root") and not review else ("../" * depth or "./")
        page.setdefault("noindex", False)
        page.setdefault("smart_banner", False)
        page.setdefault("og_title", page["title"].split(" | ")[0])
        page.setdefault("og_description", page["description"])
        page["noindex"] = page["noindex"] or not production
        canonical_path = page.get("canonical_to", page["out"])
        page["canonical"] = abs_url(canonical_path.removesuffix("index.html"))

        css = minify_css(css_src.replace("__ROOT__", root))
        csp = "" if review else "; ".join([
            "default-src 'self'",
            "script-src " + " ".join(script_src),
            f"style-src 'self' 'sha256-{sha256_b64(css)}'",
            "img-src 'self' data:",
            "font-src 'self'",
            "connect-src " + " ".join(connect_src),
            "base-uri 'self'",
            "form-action 'none'",
            "object-src 'none'",
            "frame-src 'none'",
            "upgrade-insecure-requests",
        ])

        # Yapılandırılmış veri (JSON-LD)
        graph = []
        webpage = {
            "@type": "WebPage", "@id": page["canonical"] + "#sayfa", "url": page["canonical"],
            "name": page["title"], "description": page["description"], "inLanguage": "tr-TR",
            "isPartOf": {"@id": abs_url("#site")}, "dateModified": updated.isoformat(),
        }
        if page["slug"] in ("ana-sayfa", "program-hakkinda"):
            webpage["about"] = {"@id": app["@id"]}
        if page.get("crumb"):
            webpage["breadcrumb"] = {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": cfg["program"]["name"], "item": abs_url("")},
                {"@type": "ListItem", "position": 2, "name": page["crumb"], "item": page["canonical"]},
            ]}
        if page["slug"] not in ("404", "basla"):
            graph += [webpage, org, app]
        if page["slug"] == "ana-sayfa" and not page.get("variant"):
            graph.append({"@type": "WebSite", "@id": abs_url("#site"), "url": abs_url(""),
                          "name": cfg["program"]["name"], "inLanguage": "tr-TR", "publisher": {"@id": org["@id"]}})
            graph.append({"@type": "FAQPage", "@id": page["canonical"] + "#sss", "mainEntity": [
                {"@type": "Question", "name": i["q"], "acceptedAnswer": {"@type": "Answer", "text": i["a"]}}
                for i in sss if not i["onay"]]})
        jsonld = safe_json({"@context": "https://schema.org", "@graph": graph}) if graph else ""

        ctx = dict(
            cfg=cfg, page=page, root=root, production=production, preview=not production,
            css=Markup(css), csp=csp, head_js=Markup(head_js), jsonld=jsonld,
            client_config=safe_json(client_config), asset_version=asset_version,
            hero=page.get("hero", LANDING_HERO), sss=sss,
            share=share_for(page.get("share_k", "paylasim")),
            last_updated=updated.strftime("%d.%m.%Y"), last_updated_iso=updated.isoformat(),
            review=review, review_pages=review_pages, review_search=REVIEW_SEARCH,
            review_page=next(p for p in review_pages if p["out"] == page["out"]),
        )
        text = tidy_html(env.get_template(page["template"]).render(**ctx))
        if review:
            text = explicit_index(text)
        dest = OUT / page["out"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        written.append(dest)

    # Varlıklar
    for sub in ("fonts", "img", "badges"):
        shutil.copytree(SRC / "assets" / sub, OUT / "assets" / sub, dirs_exist_ok=True)
    (OUT / "assets" / "js").mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / "js" / "site.js").write_text(site_js, encoding="utf-8")
    if review:
        (OUT / "assets" / "css").mkdir(parents=True, exist_ok=True)
        shutil.copy2(SRC / "assets" / "js" / "review.js", OUT / "assets" / "js" / "review.js")
        shutil.copy2(SRC / "assets" / "css" / "review.css", OUT / "assets" / "css" / "review.css")

    # QR kodları: sayfalarda geçen her qr-<kaynak>.svg için /basla/?k=<kaynak>
    keys = set()
    for f in written:
        keys |= set(re.findall(r"assets/img/qr-([a-z0-9-]+)\.svg", f.read_text(encoding="utf-8")))
    for k in sorted(keys):
        qr = segno.make(f"{site}/basla/?k={k}", error="m", micro=False)
        qr.save(OUT / "assets" / "img" / f"qr-{k}.svg", kind="svg", scale=1, border=2,
                dark="#002755", light="#ffffff", xmldecl=False, omitsize=True,
                title="Albert Health uygulamasını indirme sayfası", nl=False)

    if review:  # inceleme kopyası arama motorlarına açılmaz
        return written

    # Arama motorları
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for page in pages:
        if page.get("sitemap"):
            sitemap.append(f"<url><loc>{html.escape(page['canonical'])}</loc>"
                           f"<lastmod>{updated.isoformat()}</lastmod></url>")
    sitemap.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(
        "# Yalnızca alan adının kökünde geçerlidir (ör. kilo.albert.health/robots.txt).\n"
        "# Arama ve yapay zekâ arama tarayıcıları engellenmez.\n"
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {site}/sitemap.xml\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    return written


# --------------------------------------------------------------------------- denetim

class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h1 = 0
        self.title = ""
        self.description = None
        self.robots = None
        self.imgs: list[dict] = []
        self.refs: list[str] = []
        self.text: list[str] = []
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "title":
            self._in_title = True
        if tag == "h1":
            self.h1 += 1
        if tag == "meta" and a.get("name") == "description":
            self.description = a.get("content", "")
        if tag == "meta" and a.get("name") == "robots":
            self.robots = a.get("content", "")
        if tag == "img":
            self.imgs.append(a)
            self.text.append(a.get("alt") or "")
        for key in ("href", "src", "srcset"):
            if key in a and a[key] is not None:
                if key == "srcset":
                    self.refs += [part.strip().split(" ")[0] for part in a[key].split(",")]
                elif not (tag == "link" and a.get("rel") in ("canonical",)):
                    self.refs.append(a[key])

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.text.append(data)


def private_terms() -> list[tuple[str, str]]:
    """Depoya girmeyen ek yasaklı terimler (.yasakli-terimler, her satıra bir düzenli ifade)."""
    f = ROOT / ".yasakli-terimler"
    if not f.exists():
        return []
    lines = [l.strip() for l in f.read_text(encoding="utf-8").splitlines()]
    return [(l, "yerel liste") for l in lines if l and not l.startswith("#")]


def lint(cfg: dict, files: list[Path]) -> list[str]:
    production = cfg["mode"] == "production"
    problems: list[str] = []
    banned = BANNED + private_terms()
    for c in cfg.get("certificates", []):
        for key, what in (("valid_until", "gözetim tarihi"), ("cycle_end", "bitiş tarihi")):
            d, m, y = c[key].split(".")
            if dt.date(int(y), int(m), int(d)) < dt.date.today():
                problems.append(f"site.toml: {c['standard']} sertifikasının {what} ({c[key]}) geçti; "
                                "yenilenen belgedeki tarihi yaz ya da sertifikayı listeden çıkar")
    for f in files:
        rel = f.relative_to(OUT).as_posix()
        s = Scan()
        s.feed(f.read_text(encoding="utf-8"))
        if s.h1 != 1:
            problems.append(f"{rel}: {s.h1} adet h1 var (1 olmalı)")
        if not (10 <= len(s.title) <= 65):
            problems.append(f"{rel}: başlık uzunluğu {len(s.title)} (en çok 65)")
        if s.description is None or not (50 <= len(s.description) <= 160):
            problems.append(f"{rel}: meta açıklama uzunluğu uygun değil ({len(s.description or '')})")
        if not production and "noindex" not in (s.robots or ""):
            problems.append(f"{rel}: önizlemede noindex olmalı")
        for img in s.imgs:
            if "alt" not in img:
                problems.append(f"{rel}: alt metni olmayan görsel {img.get('src')}")
            if not img.get("width") or not img.get("height"):
                problems.append(f"{rel}: genişlik/yükseklik eksik {img.get('src')}")
        for ref in s.refs:
            if ref == "#":
                problems.append(f"{rel}: boş bağlantı (#)")
                continue
            if re.match(r"^(https?:|mailto:|tel:|data:|#|\?)", ref) or rel == "404.html":
                continue
            target = (f.parent / urllib.parse.unquote(ref.split("#")[0].split("?")[0])).resolve()
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                problems.append(f"{rel}: kırık iç bağlantı {ref}")
        text = " ".join(s.text)
        text = re.sub(r"\s+", " ", text)
        for pattern, why in banned:
            for m in re.finditer(pattern, text, flags=re.I):
                problems.append(f"{rel}: yasaklı ifade ({why}): “{m.group(0)}”")
    return problems


def report(files: list[Path]) -> None:
    def gz(p: Path) -> int:
        return len(gzip.compress(p.read_bytes(), 9))
    print("\nSayfalar (gzip):")
    for f in files:
        print(f"  {f.relative_to(OUT).as_posix():32} {f.stat().st_size/1024:6.1f} KB  →  {gz(f)/1024:5.1f} KB")
    first = [OUT / "index.html", OUT / "assets/js/site.js", OUT / "assets/fonts/noto-sans.woff2",
             OUT / "assets/fonts/noto-sans-display.woff2", OUT / "assets/img/ekran-kilo-600.webp",
             OUT / "assets/img/albert-health.svg"]
    total = sum(gz(p) if p.suffix in (".html", ".js", ".svg") else p.stat().st_size for p in first)
    print(f"Ana sayfa ilk yükleme (yaklaşık, sıkıştırılmış): {total/1024:.0f} KB  (bütçe 500 KB)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["preview", "production"])
    ap.add_argument("--site-url")
    ap.add_argument("--review", action="store_true",
                    help="ekip inceleme kopyasını _review/ klasörüne üretir (claude.ai'de yorumlanacak sürüm)")
    args = ap.parse_args()
    cfg = load_config(args)
    global OUT
    if args.review:
        OUT = ROOT / "_review"
        cfg["mode"] = "preview"
        cfg["review"] = True
    if OUT.exists():
        shutil.rmtree(OUT)
    files = build(cfg)
    problems = lint(cfg, files)
    print(f"Mod: {'ekip inceleme kopyası' if args.review else cfg['mode']} · Adres: {cfg['site_url']} · "
          f"{len(files)} sayfa → {OUT.name}/")
    report(files)
    if problems:
        print("\nDenetim hataları:")
        for p in problems:
            print("  ✗", p)
        sys.exit(1)
    print("\nDenetim: sorun yok ✓")


if __name__ == "__main__":
    main()
