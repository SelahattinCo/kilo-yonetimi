#!/usr/bin/env python3
"""Uygulama ekranlarını, paylaşım görselini ve simgeleri üretir.

Yerelde, sitedeki görseller değiştiğinde bir kez çalıştırılır; çıktılar
src/assets/img/ altına yazılır ve depoya eklenir. CI bu betiği çalıştırmaz.

Gerekenler: Google Chrome, cwebp, ffmpeg.

    python3 tools/render.py            # hepsi
    python3 tools/render.py screens    # yalnızca uygulama ekranları
    python3 tools/render.py screens:ekran-hareket   # tek ekran
    python3 tools/render.py screens:hekim-paneli    # yalnızca hekim paneli
    python3 tools/render.py captures   # görüntü olarak alınmış ekranlar (tools/captures/)
    python3 tools/render.py og icons   # paylaşım görseli ve simgeler
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCREENS = ROOT / "tools" / "screens"
OUT = ROOT / "src" / "assets" / "img"
CHROME = os.environ.get(
    "CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)

# Ekran kitaplığındaki kayıtlardaki iOS durum çubuğu (saat 9:41'e sabit).
STATUS_BAR = """<div aria-hidden="true" style="position:absolute;top:0;left:0;right:0;height:54px;z-index:5;box-sizing:border-box;padding:4px 28px 0 42px;display:flex;align-items:center;justify-content:space-between;color:{c};font-family:-apple-system,'SF Pro Text','Helvetica Neue',system-ui,sans-serif">
<span style="font-size:17px;font-weight:600;letter-spacing:-0.2px">9:41</span>
<span style="display:flex;align-items:center;gap:6px">
<svg width="19" height="12" viewBox="0 0 19 12"><rect x="0" y="8" width="3.4" height="4" rx="1" fill="{c}"/><rect x="5" y="5.5" width="3.4" height="6.5" rx="1" fill="{c}"/><rect x="10" y="3" width="3.4" height="9" rx="1" fill="{c}"/><rect x="15" y="0" width="3.4" height="12" rx="1" fill="{c}"/></svg>
<svg width="17" height="12" viewBox="0 0 17 12"><path d="M8.5 2.3c2.4 0 4.6.9 6.2 2.5l1.2-1.2A10.4 10.4 0 0 0 8.5.5 10.4 10.4 0 0 0 1.1 3.6l1.2 1.2a8.7 8.7 0 0 1 6.2-2.5z" fill="{c}"/><path d="M8.5 5.8c1.4 0 2.7.5 3.7 1.4l1.2-1.2a7 7 0 0 0-9.8 0l1.2 1.2c1-.9 2.3-1.4 3.7-1.4z" fill="{c}"/><path d="M8.5 9.2c.5 0 1 .2 1.3.5L8.5 11.5 7.2 9.7c.3-.3.8-.5 1.3-.5z" fill="{c}"/></svg>
<span style="display:flex;align-items:center;gap:1px"><span style="position:relative;width:27px;height:13px;border-radius:4px;border:1px solid {c};box-sizing:border-box;opacity:.9;display:block"><span style="position:absolute;left:1.5px;top:1.5px;bottom:1.5px;width:18px;border-radius:2px;background:{c};display:block"></span></span><span style="width:1.5px;height:4.5px;border-radius:0 1px 1px 0;background:{c};opacity:.5;display:block"></span></span>
</span></div>"""

# (kaynak dosya, çıktı adı, durum çubuğu rengi, çıktı genişlikleri)
PHONE_SCREENS = [
    ("Ekran-Kilo-Grafik.dc.html", "ekran-kilo", "#000000"),
    ("Ekran-Hatirlatici.dc.html", "ekran-hatirlatici", "#000000"),
    ("Ekran-Ogun-Kaydi.dc.html", "ekran-ogun", "#FFFFFF"),
    ("Ekran-Hareket.dc.html", "ekran-hareket", "#000000"),
    # Ekran tuvalindeki kaynaklardan; örnek veriler sitedeki örnek kullanıcıya göre
    ("Ekran-Kilo-Giris.dc.html", "ekran-kilo-giris", "#000000"),
    ("Ekran-Kosu-Kaydi.dc.html", "ekran-kosu", "#000000"),
]

# Ekran tuvalinden daha önce görüntüye çevrilmiş çizimler (880×1912, durum çubuğu
# boş bırakılmış). Fotoğraflı ekranlar bu yolla alınır; yalnızca 9:41 durum çubuğu
# eklenir, ekranın kendisine dokunulmaz. Kaynaklar tools/captures/ altındadır.
CAPTURES = [
    ("Yolculugum-A2-IcerikIrade.webp", "ekran-icerik", "#FFFFFF"),
    ("Yolculugum-A3-TebriklerIrade.webp", "ekran-gorev", "#FFFFFF"),
    # Tanıtım videosunda kullanılan ekranlar (video oturumunun ekranlar/ klasörü)
    ("Sagligim-Olcum-02-Liste.webp", "ekran-olcumler", "#000000"),
    ("Bugun-Aktivite-01-Sec.webp", "ekran-aktivite-sec", "#000000"),
]
CAPTURE_DIR = ROOT / "tools" / "captures"
PHONE_WIDTHS = (300, 600)  # 1x ve 2x; telefon çerçevesindeki görüntü 300 px


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def chrome_shot(html: Path, png: Path, w: int, h: int, scale: float = 1) -> None:
    with tempfile.TemporaryDirectory() as profile:
        run([
            CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--no-first-run", "--no-default-browser-check", "--mute-audio",
            f"--user-data-dir={profile}",
            f"--window-size={w},{h}", f"--force-device-scale-factor={scale}",
            "--virtual-time-budget=8000", "--default-background-color=00000000",
            f"--screenshot={png}", html.as_uri(),
        ])
    if not png.exists():
        sys.exit(f"Chrome ekran görüntüsü üretmedi: {html.name}")


def to_webp(png: Path, out: Path, width: int, quality: int = 86) -> None:
    run(["cwebp", "-quiet", "-q", str(quality), "-m", "6", "-sharp_yuv",
         "-resize", str(width), "0", str(png), "-o", str(out)])


def prepare(src: Path, work: Path, status_color: str | None) -> Path:
    s = src.read_text(encoding="utf-8")
    s = s.replace('<script src="./support.js"></script>', "")
    s = s.replace("/_blob/7e886e5a82988b49870db926ae9622b6", "assets/ogun.jpg")
    s = s.replace("/_blob/d98e172a2eb0bb47421272afc67f4cdd", "assets/albert-health.svg")
    if status_color:
        m = re.search(r'<div style="width: 440px; height: 956px;[^>]*>', s)
        if not m:
            sys.exit(f"Kök öğe bulunamadı: {src.name}")
        s = s[: m.end()] + STATUS_BAR.format(c=status_color) + s[m.end():]
    out = work / src.name
    out.write_text(s, encoding="utf-8")
    return out


def screens(only: set[str] | None = None) -> None:
    """Ekranları üretir. only verilirse yalnızca o adlardaki ekranlar (hekim paneli hariç)."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(SCREENS / "assets", work / "assets")
        shutil.copy(OUT / "albert-health.svg", work / "assets" / "albert-health.svg")
        for name, slug, color in PHONE_SCREENS:
            if only and slug not in only:
                continue
            html = prepare(SCREENS / name, work, color)
            png = work / f"{slug}.png"
            chrome_shot(html, png, 440, 956, scale=2)
            for wdt in PHONE_WIDTHS:
                to_webp(png, OUT / f"{slug}-{wdt}.webp", wdt)
            print("ekran:", slug)
        if only and "hekim-paneli" not in only:
            return
        # Hekim paneli: yalnızca ana içerik alanı (sol menü kırpılır).
        html = prepare(SCREENS / "Ekran-Doktor-Paneli.dc.html", work, None)
        png = work / "panel.png"
        chrome_shot(html, png, 1440, 900, scale=2)
        # Geniş kırpma (masaüstü) ve dar kırpma (mobil); sol menü ve üst çubuk dışarıda.
        for name, (x, y, w, h), widths in (
            ("hekim-paneli", (314, 64, 2566, 1076), (800, 1600)),
            ("hekim-paneli-dar", (314, 64, 1290, 1076), (400, 800)),
        ):
            crop = work / f"{name}.png"
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(png),
                 "-vf", f"crop={w}:{h}:{x}:{y}", str(crop)])
            for wdt in widths:
                to_webp(crop, OUT / f"{name}-{wdt}.webp", wdt, quality=84)
        if os.environ.get("KEEP_PNG"):
            shutil.copy(png, ROOT / "tools" / "panel-full.png")
        print("ekran: hekim-paneli")


def captures(only: set[str] | None = None) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name, slug, color in CAPTURES:
            if only and slug not in only:
                continue
            shutil.copy(CAPTURE_DIR / name, work / name)
            html = work / f"{slug}.html"
            html.write_text(
                '<!doctype html><meta charset="utf-8"><style>html,body{margin:0}'
                'div{position:relative;width:440px;height:956px;overflow:hidden}'
                'img{display:block;width:440px;height:956px}</style>'
                f'<div><img src="{name}" alt="">{STATUS_BAR.format(c=color)}</div>',
                encoding="utf-8")
            png = work / f"{slug}.png"
            chrome_shot(html, png, 440, 956, scale=2)
            for wdt in PHONE_WIDTHS:
                to_webp(png, OUT / f"{slug}-{wdt}.webp", wdt)
            print("ekran:", slug)


def og() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for f in ("albert-health.svg", "ekran-kilo-600.webp", "favicon.svg"):
            shutil.copy(OUT / f, work / f)
        for f in (ROOT / "src" / "assets" / "fonts").glob("*.woff2"):
            shutil.copy(f, work / f.name)
        html = work / "og.html"
        shutil.copy(ROOT / "tools" / "og.html", html)
        png = work / "og.png"
        chrome_shot(html, png, 1200, 630, scale=1)
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(png), "-q:v", "3",
             str(OUT / "og.jpg")])
        print("paylaşım görseli: og.jpg")


def icons() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copy(OUT / "favicon.svg", work / "favicon.svg")
        for size, name in ((180, "apple-touch-icon.png"), (32, "favicon-32.png")):
            html = work / f"icon{size}.html"
            html.write_text(
                f'<!doctype html><style>html,body{{margin:0;background:transparent}}'
                f'img{{display:block;width:{size}px;height:{size}px}}</style>'
                f'<img src="favicon.svg" alt="">', encoding="utf-8")
            chrome_shot(html, OUT / name, size, size, scale=1)
        print("simgeler: apple-touch-icon.png, favicon-32.png")


if __name__ == "__main__":
    jobs = sys.argv[1:] or ["screens", "captures", "og", "icons"]
    for job in jobs:
        name, _, arg = job.partition(":")
        if name in ("screens", "captures") and arg:
            # ör. screens:ekran-hareket ya da captures:ekran-kosu,ekran-olcumler
            {"screens": screens, "captures": captures}[name](set(arg.split(",")))
        else:
            {"screens": screens, "captures": captures, "og": og, "icons": icons}[name]()
