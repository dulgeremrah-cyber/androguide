#!/usr/bin/env python3
"""Paylaşım resimlerini (link önizlemesi, 1200x630 PNG) üretir: varliklar/paylasim-tr.png vb.

Kullanım: python3 gorsel_uret.py
Bilgisayarda Google Chrome kurulu olmalı. Resimler değişmedikçe tekrar çalıştırmaya gerek yok;
üretilen PNG'ler depoya eklenir, build.py onları docs/ klasörüne kopyalar.
"""
import html
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
import build  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

SABLON = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:wght@400&family=Inter:wght@400;500&display=swap">
<style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden}}
body{{background:#0f3d47;color:#fff;font-family:Inter,Arial,sans-serif;display:flex;align-items:center;
     padding:0 80px;box-sizing:border-box;gap:56px}}
.metin{{flex:1}}
.logo{{font-family:Fraunces,Georgia,serif;font-size:40px;margin-bottom:40px}}
.ust{{font-size:22px;letter-spacing:4px;text-transform:uppercase;color:#8fd6d0;margin-bottom:20px}}
h1{{font-family:Fraunces,Georgia,serif;font-weight:400;font-size:62px;line-height:1.1;margin:0 0 24px}}
p{{font-size:26px;line-height:1.5;color:#c3d9dc;margin:0}}
svg{{width:380px;height:auto;flex:0 0 380px}}
</style></head><body>
<div class="metin"><div class="logo">{site}</div><div class="ust">{ust}</div><h1>{baslik}</h1><p>{alt}</p></div>
{cizim}
</body></html>"""


def ana_baslik(dil):
    for dosya in (KOK / "icerik" / dil).glob("*.html"):
        s = build.sayfa_oku(dosya, dil)
        if s["tur"] == "anasayfa":
            return s["baslik"]
    raise SystemExit(f"{dil}: ana sayfa bulunamadı")


def main():
    if not Path(CHROME).exists():
        raise SystemExit("Google Chrome bulunamadı: " + CHROME)
    ayar = build.ayarlari_oku()
    with tempfile.TemporaryDirectory() as gecici:
        gecici = Path(gecici)
        for dil in build.DILLER:
            u = build.UI[dil]
            sayfa = gecici / f"{dil}.html"
            sayfa.write_text(SABLON.format(
                site=html.escape(ayar["site_adi"]), ust=html.escape(u["ust_yazi"]),
                baslik=html.escape(ana_baslik(dil)), alt=html.escape(u["alt_baslik"]),
                cizim=build.VITRIN_CIZIM), encoding="utf-8")
            png = gecici / f"{dil}.png"
            subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1200,630",
                            "--virtual-time-budget=5000", f"--screenshot={png}", sayfa.as_uri()],
                           check=True, capture_output=True, timeout=120)
            hedef = build.VARLIK / build.PAYLASIM_RESMI.format(dil=dil)
            shutil.copy(png, hedef)
            print("üretildi:", hedef.relative_to(KOK))


if __name__ == "__main__":
    main()
