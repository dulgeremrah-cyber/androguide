#!/usr/bin/env python3
"""AndroGuide site üreticisi.

icerik/tr ve icerik/en klasörlerindeki sayfalardan docs/ klasörüne
yayınlanacak siteyi üretir. Ek program gerekmez (yalnızca Python 3).

Kullanım:  python3 build.py
"""
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
ICERIK = KOK / "icerik"
VARLIK = KOK / "varliklar"
VARSAYILAN_CIKTI = KOK / "docs"

DILLER = ("tr", "en", "pl")          # ilki varsayılan dil (x-default)
ON_EK = {"tr": "/", "en": "/en/", "pl": "/pl/"}
OG_DIL = {"tr": "tr_TR", "en": "en_GB", "pl": "pl_PL"}
TURLER = {"anasayfa", "rehber", "yazi", "sayfa"}
DURUMLAR = {"yayinda", "taslak"}
ZORUNLU = ("adres", "tur", "durum", "tibbi", "baslik", "seo_baslik", "aciklama", "karsilik")

UI = {
    "tr": {
        "atla": "İçeriğe geç",
        "dil_menu": "Dil",
        "ust_yazi": "Erkek sağlığı rehberi",
        "alt_baslik": "Utanmadan oku. Sade dille, adım adım bilgi.",
        "dugme": "Konunu seç",
        "konular": "Konular",
        "yazilar": "Bu rehberdeki yazılar",
        "diger": "Bu rehberdeki diğer yazılar",
        "yakinda": "Yakında",
        "ana_sayfa": "Ana sayfa",
        "yol": "Bulunduğunuz yer",
        "guncelleme": "Son güncelleme",
        "okuma": "dk okuma",
        "kontrol": "Ürolog kontrolünden geçmiştir",
        "uyari": "Bu yazı bilgilendirme amaçlıdır, tıbbi tavsiye değildir ve muayenenin yerini tutmaz. Sağlık sorununuz için bir hekime başvurun.",
        "alt_uyari": "Bu sitedeki bilgiler tıbbi tavsiye değildir.",
        "uyari_sayfasi": "tibbi-uyari",
        "uyari_link": "Tıbbi uyarı",
        "rehbere_don": "Rehbere dön",
        "aylar": ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
                  "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"],
    },
    "en": {
        "atla": "Skip to content",
        "dil_menu": "Language",
        "ust_yazi": "Men's health guide",
        "alt_baslik": "Read without embarrassment. Plain language, step by step.",
        "dugme": "Choose a topic",
        "konular": "Topics",
        "yazilar": "Articles in this guide",
        "diger": "More in this guide",
        "yakinda": "Coming soon",
        "ana_sayfa": "Home",
        "yol": "Breadcrumb",
        "guncelleme": "Last updated",
        "okuma": "min read",
        "kontrol": "Reviewed by a urologist",
        "uyari": "This article is for information only. It is not medical advice and does not replace a medical examination. See a doctor about any health problem.",
        "alt_uyari": "The information on this site is not medical advice.",
        "uyari_sayfasi": "medical-disclaimer",
        "uyari_link": "Medical disclaimer",
        "rehbere_don": "Back to the guide",
        "aylar": ["January", "February", "March", "April", "May", "June", "July",
                  "August", "September", "October", "November", "December"],
    },
    "pl": {
        "atla": "Przejdź do treści",
        "dil_menu": "Język",
        "ust_yazi": "Przewodnik po zdrowiu mężczyzn",
        "alt_baslik": "Czytaj bez skrępowania. Prostym językiem, krok po kroku.",
        "dugme": "Wybierz temat",
        "konular": "Tematy",
        "yazilar": "Artykuły w tym przewodniku",
        "diger": "Więcej w tym przewodniku",
        "yakinda": "Wkrótce",
        "ana_sayfa": "Strona główna",
        "yol": "Ścieżka nawigacji",
        "guncelleme": "Ostatnia aktualizacja",
        "okuma": "min czytania",
        "kontrol": "Sprawdzone przez urologa",
        "uyari": "Ten artykuł ma charakter wyłącznie informacyjny. Nie jest poradą medyczną i nie zastępuje badania lekarskiego. W razie problemów zdrowotnych skonsultuj się z lekarzem.",
        "alt_uyari": "Informacje na tej stronie nie stanowią porady medycznej.",
        "uyari_sayfasi": "zastrzezenia-medyczne",
        "uyari_link": "Zastrzeżenia medyczne",
        "rehbere_don": "Wróć do przewodnika",
        # dopełniacz: "11 grudnia 2026"
        "aylar": ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca",
                  "sierpnia", "września", "października", "listopada", "grudnia"],
    },
}

# Ana sayfa kapak çizimi (koyu zemin üstünde). Paylaşım resmi de bunu kullanır.
VITRIN_CIZIM = (
    '<svg class="vitrin-cizim" viewBox="0 0 320 240" aria-hidden="true" focusable="false">'
    '<circle cx="160" cy="120" r="100" fill="none" stroke="#8fd6d0" stroke-opacity=".45" stroke-width="1.5"/>'
    '<circle cx="160" cy="120" r="78" fill="#13757a" fill-opacity=".45"/>'
    '<path d="M231 49L262 18M244 18H262V36" fill="none" stroke="#8fd6d0" stroke-width="3" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="146" cy="96" r="26" fill="#8fd6d0"/>'
    '<path d="M92 188Q92 136 146 136Q200 136 200 188Z" fill="#8fd6d0"/>'
    '<rect x="186" y="128" width="96" height="76" rx="8" fill="#fff"/>'
    '<circle cx="202" cy="148" r="6" fill="#13757a"/><path d="M199 148l2 2 4-4" fill="none" stroke="#fff" stroke-width="1.6"/>'
    '<circle cx="202" cy="166" r="6" fill="#13757a"/><path d="M199 166l2 2 4-4" fill="none" stroke="#fff" stroke-width="1.6"/>'
    '<circle cx="202" cy="184" r="6" fill="#13757a"/><path d="M199 184l2 2 4-4" fill="none" stroke="#fff" stroke-width="1.6"/>'
    '<path d="M214 148H268M214 166H260M214 184H250" stroke="#d5e1e3" stroke-width="5" stroke-linecap="round"/>'
    '<circle cx="58" cy="62" r="3" fill="#8fd6d0"/><circle cx="276" cy="222" r="3" fill="#8fd6d0"/>'
    '<circle cx="44" cy="168" r="2" fill="#8fd6d0"/></svg>')

# Paylaşım resmi (WhatsApp, Facebook vb. link önizlemesi): gorsel_uret.py üretir
PAYLASIM_RESMI = "paylasim-{dil}.png"


class IcerikHatasi(Exception):
    pass


def e(metin):
    """HTML içinde güvenli yazı."""
    return html.escape(str(metin), quote=True)


# ---------------------------------------------------------------- okuma

def ayarlari_oku():
    return json.loads((KOK / "ayarlar.json").read_text(encoding="utf-8"))


def sayfa_oku(yol, dil):
    metin = yol.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--(.*?)-->\s*", metin, re.S)
    if not m:
        raise IcerikHatasi(f"{yol.name}: en üstte <!-- {{...}} --> bilgi bloğu yok")
    try:
        bilgi = json.loads(m.group(1))
    except json.JSONDecodeError as hata:
        raise IcerikHatasi(f"{yol.name}: bilgi bloğu okunamadı ({hata})")
    eksik = [k for k in ZORUNLU if k not in bilgi]
    if eksik:
        raise IcerikHatasi(f"{yol.name}: eksik alan(lar): {', '.join(eksik)}")
    if bilgi["tur"] not in TURLER:
        raise IcerikHatasi(f"{yol.name}: tur '{bilgi['tur']}' geçersiz")
    if bilgi["durum"] not in DURUMLAR:
        raise IcerikHatasi(f"{yol.name}: durum '{bilgi['durum']}' geçersiz (yayinda/taslak)")
    if bilgi["adres"] and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", bilgi["adres"]):
        raise IcerikHatasi(f"{yol.name}: adres yalnızca küçük harf, rakam ve tire içermeli")
    k = bilgi["karsilik"]
    if not isinstance(k, dict) or dil in k or not set(k) <= set(DILLER):
        raise IcerikHatasi(f"{yol.name}: karsilik, diğer dillerdeki adresleri veren bir sözlük olmalı "
                           f'(ör. {{"en": "...", "pl": "..."}})')
    bilgi["govde"] = metin[m.end():].strip()
    bilgi["dil"] = dil
    bilgi["dosya"] = f"{dil}/{yol.name}"
    return bilgi


def tum_sayfalar():
    sayfalar = []
    for dil in DILLER:
        for yol in sorted((ICERIK / dil).glob("*.html")):
            sayfalar.append(sayfa_oku(yol, dil))
    gorulen = {}
    for s in sayfalar:
        anahtar = (s["dil"], s["adres"])
        if anahtar in gorulen:
            raise IcerikHatasi(f"Aynı adres iki kez: {s['dosya']} ve {gorulen[anahtar]}")
        gorulen[anahtar] = s["dosya"]
    return sayfalar


# ---------------------------------------------------------------- kurallar

def yayinlanir(s, ayar):
    """Sayfa siteye çıkar mı?"""
    if s["durum"] != "yayinda":
        return False
    if onay_bekliyor(s) and ayar["onaysiz_tibbi_sayfalar"] == "gizle":
        return False
    return True


def onay_bekliyor(s):
    return bool(s["tibbi"]) and not s.get("uroloji_onayi", False)


def indekslenir(s, ayar):
    """Google'a açık mı (noindex olmayan, site haritasındaki sayfa)?"""
    if not yayinlanir(s, ayar):
        return False
    return not (onay_bekliyor(s) and ayar["onaysiz_tibbi_sayfalar"] == "noindex")


def yol_adresi(dil, adres):
    return ON_EK[dil] + (adres + "/" if adres else "")


def tarih_yaz(iso, dil):
    yil, ay, gun = (int(x) for x in iso.split("-"))
    ay_adi = UI[dil]["aylar"][ay - 1]
    return f"{gun} {ay_adi} {yil}"


def okuma_suresi(govde):
    kelime = len(re.sub(r"<[^>]+>", " ", govde).split())
    return max(1, -(-kelime // 200))  # yukarı yuvarla


# ---------------------------------------------------------------- üretim

class Site:
    def __init__(self, ayar, sayfalar, css_surum):
        self.ayar = ayar
        self.sayfalar = sayfalar
        self.css_surum = css_surum
        self.alan = ayar["alan_adi"].rstrip("/")

    def bul(self, dil, adres):
        for s in self.sayfalar:
            if s["dil"] == dil and s["adres"] == adres:
                return s
        return None

    def karsiliklar(self, s):
        """Sayfanın yayındaki tüm dil sürümleri (kendisi dahil), DILLER sırasıyla: {dil: sayfa}."""
        grup = {s["dil"]: s}
        for dil, adres in s["karsilik"].items():
            k = self.bul(dil, adres)
            if k and yayinlanir(k, self.ayar):
                grup[dil] = k
        return {d: grup[d] for d in DILLER if d in grup}

    def dil_grubu_indeksli(self, s):
        """hreflang/site haritası için: Google'a açık sürümler (kendisi açıksa)."""
        if not indekslenir(s, self.ayar):
            return {}
        return {d: k for d, k in self.karsiliklar(s).items() if indekslenir(k, self.ayar)}

    def rehber_yazilari(self, dil, konu):
        yazilar = [s for s in self.sayfalar
                   if s["dil"] == dil and s["tur"] == "yazi" and s.get("konu") == konu]
        return sorted(yazilar, key=lambda s: s.get("sira", 99))

    def rehber(self, s):
        for r in self.sayfalar:
            if r["dil"] == s["dil"] and r["tur"] == "rehber" and r.get("konu") == s.get("konu"):
                return r if yayinlanir(r, self.ayar) else None
        return None

    def tam(self, dil, adres):
        return self.alan + yol_adresi(dil, adres)

    # ---- parçalar

    def bas(self, s):
        dil = s["dil"]
        satirlar = [
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f'<title>{e(s["seo_baslik"])}</title>',
            f'<meta name="description" content="{e(s["aciklama"])}">',
        ]
        if not indekslenir(s, self.ayar):
            satirlar.append('<meta name="robots" content="noindex, follow">')
        satirlar.append(f'<link rel="canonical" href="{self.tam(dil, s["adres"])}">')
        grup = self.dil_grubu_indeksli(s)
        if len(grup) > 1:
            for d, k in grup.items():
                satirlar.append(f'<link rel="alternate" hreflang="{d}" href="{self.tam(d, k["adres"])}">')
            varsayilan = next(iter(grup.values()))  # DILLER sırasında ilk mevcut dil
            satirlar.append(f'<link rel="alternate" hreflang="x-default" '
                            f'href="{self.tam(varsayilan["dil"], varsayilan["adres"])}">')
        og_tur = "article" if s["tur"] == "yazi" else "website"
        satirlar += [
            f'<meta property="og:type" content="{og_tur}">',
            f'<meta property="og:site_name" content="{e(self.ayar["site_adi"])}">',
            f'<meta property="og:title" content="{e(s["seo_baslik"])}">',
            f'<meta property="og:description" content="{e(s["aciklama"])}">',
            f'<meta property="og:url" content="{self.tam(dil, s["adres"])}">',
            f'<meta property="og:locale" content="{OG_DIL[dil]}">',
            f'<meta property="og:image" content="{self.ayar["alan_adi"]}/{PAYLASIM_RESMI.format(dil=dil)}">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            f'<meta property="og:image:alt" content="{e(self.ayar["site_adi"])}: {e(UI[dil]["ust_yazi"])}">',
            '<meta name="twitter:card" content="summary_large_image">',
            '<meta name="theme-color" content="#0f3d47">',
            '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
            '<link rel="preconnect" href="https://fonts.googleapis.com">',
            '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:wght@400;500&amp;family=Inter:wght@400;500;600&amp;display=swap">',
            f'<link rel="stylesheet" href="/site.css?v={self.css_surum}">',
            self.yapisal_veri(s),
        ]
        return "\n".join(satirlar)

    def yapisal_veri(self, s):
        dil = s["dil"]
        url = self.tam(dil, s["adres"])
        veri = []
        if s["tur"] == "anasayfa":
            veri.append({"@context": "https://schema.org", "@type": "WebSite",
                         "name": self.ayar["site_adi"], "url": url, "inLanguage": dil})
        else:
            if s["tur"] == "yazi":
                makale = {"@context": "https://schema.org", "@type": "Article",
                          "headline": s["baslik"], "description": s["aciklama"],
                          "inLanguage": dil, "mainEntityOfPage": url,
                          "datePublished": s["yayin"], "dateModified": s["guncelleme"],
                          "author": {"@type": "Organization", "name": self.ayar["site_adi"], "url": self.alan + "/"},
                          "publisher": {"@type": "Organization", "name": self.ayar["site_adi"], "url": self.alan + "/"}}
                veri.append(makale)
            veri.append({"@context": "https://schema.org", "@type": "BreadcrumbList",
                         "itemListElement": [
                             {"@type": "ListItem", "position": i + 1, "name": ad, "item": self.alan + yol}
                             for i, (ad, yol) in enumerate(self.yol_parcalari(s))]})
        govde = json.dumps(veri[0] if len(veri) == 1 else veri, ensure_ascii=False)
        return '<script type="application/ld+json">' + govde.replace("</", "<\\/") + "</script>"

    def yol_parcalari(self, s):
        dil = s["dil"]
        parcalar = [(UI[dil]["ana_sayfa"], yol_adresi(dil, ""))]
        if s["tur"] == "yazi":
            r = self.rehber(s)
            if r:
                parcalar.append((r["baslik"], yol_adresi(dil, r["adres"])))
        parcalar.append((s["baslik"], yol_adresi(dil, s["adres"])))
        return parcalar

    def ust(self, s):
        dil = s["dil"]
        grup = self.karsiliklar(s)
        # Karşılığı olmayan dilde o dilin ana sayfasına gider.
        hedef = {d: yol_adresi(d, grup[d]["adres"]) if d in grup else yol_adresi(d, "") for d in DILLER}
        linkler = []
        for d in DILLER:
            ozel = ' aria-current="true"' if d == dil else ""
            linkler.append(f'<a href="{hedef[d]}" hreflang="{d}" lang="{d}"{ozel}>{d.upper()}</a>')
        return (f'<a class="atla" href="#icerik">{e(UI[dil]["atla"])}</a>\n'
                f'<header class="ust"><div class="kap">'
                f'<a class="logo" href="{yol_adresi(dil, "")}">{e(self.ayar["site_adi"])}</a>'
                f'<nav class="dil" aria-label="{e(UI[dil]["dil_menu"])}">{" · ".join(linkler)}</nav>'
                f'</div></header>')

    def alt(self, s):
        dil = s["dil"]
        u = UI[dil]
        return (f'<footer class="alt"><div class="kap">'
                f'<p>{e(u["alt_uyari"])} <a href="{yol_adresi(dil, u["uyari_sayfasi"])}">{e(u["uyari_link"])}</a></p>'
                f'<p>© {e(self.ayar["site_adi"])}</p>'
                f'</div></footer>')

    def yol_cubugu(self, s):
        parcalar = self.yol_parcalari(s)
        ogeler = []
        for i, (ad, yol) in enumerate(parcalar):
            if i == len(parcalar) - 1:
                ogeler.append(f'<li><span aria-current="page">{e(ad)}</span></li>')
            else:
                ogeler.append(f'<li><a href="{yol}">{e(ad)}</a></li>')
        return f'<nav class="yol" aria-label="{e(UI[s["dil"]]["yol"])}"><ol>{"".join(ogeler)}</ol></nav>'

    def kart(self, no, baslik, kisa, href, dil):
        rozet = "" if href else f' <span class="rozet">{e(UI[dil]["yakinda"])}</span>'
        ic = (f'<span class="kart-no">{no:02d}</span><span class="kart-govde">'
              f'<span class="kart-baslik">{e(baslik)}{rozet}</span>'
              f'<span class="kart-kisa">{e(kisa)}</span></span>')
        if href:
            return f'<li><a class="kart" href="{href}">{ic}</a></li>'
        return f'<li><div class="kart yakinda">{ic}</div></li>'

    # ---- sayfa türleri

    def ana_sayfa(self, s):
        dil = s["dil"]
        u = UI[dil]
        kartlar = []
        konular = sorted(self.ayar["konular"][dil],
                         key=lambda k: 0 if (k["rehber"] and self.rehber_acik(dil, k["rehber"])) else 1)
        for i, k in enumerate(konular, 1):
            href = yol_adresi(dil, k["rehber"]) if k["rehber"] and self.rehber_acik(dil, k["rehber"]) else None
            kartlar.append(self.kart(i, k["ad"], k["kisa"], href, dil))
        return (f'<section class="vitrin"><div class="kap"><div class="vitrin-metin">'
                f'<span class="ust-yazi">{e(u["ust_yazi"])}</span>'
                f'<h1>{e(s["baslik"])}</h1>'
                f'<p>{e(u["alt_baslik"])}</p>'
                f'<a class="dugme" href="#konular">{e(u["dugme"])}</a>'
                f'</div>{VITRIN_CIZIM}</div></section>'
                f'<div class="kap">'
                f'<section class="liste" id="konular" aria-labelledby="konular-baslik">'
                f'<h2 class="etiket" id="konular-baslik">{e(u["konular"])}</h2>'
                f'<ol>{"".join(kartlar)}</ol></section></div>')

    def rehber_acik(self, dil, adres):
        r = self.bul(dil, adres)
        return bool(r and yayinlanir(r, self.ayar))

    def rehber_sayfasi(self, s):
        dil = s["dil"]
        kartlar = []
        for i, y in enumerate(self.rehber_yazilari(dil, s.get("konu")), 1):
            href = yol_adresi(dil, y["adres"]) if yayinlanir(y, self.ayar) else None
            kartlar.append(self.kart(i, y["baslik"], y.get("kisa", ""), href, dil))
        return (f'<div class="kap">{self.yol_cubugu(s)}'
                f'<article class="yazi"><h1>{e(s["baslik"])}</h1>{s["govde"]}</article>'
                f'<section class="liste" aria-labelledby="yazilar-baslik">'
                f'<h2 class="etiket" id="yazilar-baslik">{e(UI[dil]["yazilar"])}</h2>'
                f'<ol>{"".join(kartlar)}</ol></section>'
                f'{self.uyari_kutusu(dil)}</div>')

    def uyari_kutusu(self, dil):
        return f'<aside class="uyari"><p>{e(UI[dil]["uyari"])}</p></aside>'

    def yazi_sayfasi(self, s):
        dil = s["dil"]
        u = UI[dil]
        bilgi = [f'{e(u["guncelleme"])}: <time datetime="{e(s["guncelleme"])}">{e(tarih_yaz(s["guncelleme"], dil))}</time>',
                 f'{okuma_suresi(s["govde"])} {e(u["okuma"])}']
        if s.get("uroloji_onayi"):
            kim = f' ({e(s["kontrol_eden"])})' if s.get("kontrol_eden") else ""
            bilgi.append(f'{e(u["kontrol"])}{kim}')
        ilgili = ""
        r = self.rehber(s)
        digerleri = [y for y in self.rehber_yazilari(dil, s.get("konu"))
                     if y is not s and yayinlanir(y, self.ayar)]
        if digerleri:
            ogeler = "".join(self.kart(i, y["baslik"], y.get("kisa", ""), yol_adresi(dil, y["adres"]), dil)
                             for i, y in enumerate(digerleri, 1))
            ilgili = (f'<section class="liste ilgili" aria-labelledby="diger-baslik">'
                      f'<h2 class="etiket" id="diger-baslik">{e(u["diger"])}</h2><ol>{ogeler}</ol></section>')
        if r:
            ilgili += f'<p><a href="{yol_adresi(dil, r["adres"])}">← {e(u["rehbere_don"])}: {e(r["baslik"])}</a></p>'
        return (f'<div class="kap">{self.yol_cubugu(s)}'
                f'<article class="yazi"><h1>{e(s["baslik"])}</h1>'
                f'<p class="bilgi-satiri">{" · ".join(bilgi)}</p>'
                f'{s["govde"]}{self.uyari_kutusu(dil)}</article>{ilgili}</div>')

    def duz_sayfa(self, s):
        return (f'<div class="kap">{self.yol_cubugu(s)}'
                f'<article class="yazi"><h1>{e(s["baslik"])}</h1>{s["govde"]}</article></div>')

    def sayfa_html(self, s):
        govde = {"anasayfa": self.ana_sayfa, "rehber": self.rehber_sayfasi,
                 "yazi": self.yazi_sayfasi, "sayfa": self.duz_sayfa}[s["tur"]](s)
        return (f'<!doctype html>\n<html lang="{s["dil"]}">\n<head>\n{self.bas(s)}\n</head>\n<body>\n'
                f'{self.ust(s)}\n<main id="icerik">{govde}</main>\n{self.alt(s)}\n</body>\n</html>\n')

    # ---- site geneli dosyalar

    def site_haritasi(self):
        satirlar = ['<?xml version="1.0" encoding="UTF-8"?>',
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                    'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
        for s in self.sayfalar:
            if not indekslenir(s, self.ayar):
                continue
            satirlar.append("  <url>")
            satirlar.append(f'    <loc>{self.tam(s["dil"], s["adres"])}</loc>')
            satirlar.append(f'    <lastmod>{s["guncelleme"]}</lastmod>')
            grup = self.dil_grubu_indeksli(s)
            if len(grup) > 1:
                for d, x in grup.items():
                    satirlar.append(f'    <xhtml:link rel="alternate" hreflang="{d}" '
                                    f'href="{self.tam(d, x["adres"])}"/>')
            satirlar.append("  </url>")
        satirlar.append("</urlset>")
        return "\n".join(satirlar) + "\n"

    def robots(self):
        return f"User-agent: *\nAllow: /\n\nSitemap: {self.alan}/sitemap.xml\n"

    def bulunamadi(self):
        return ('<!doctype html>\n<html lang="tr">\n<head>\n<meta charset="utf-8">\n'
                '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                '<title>Sayfa bulunamadı | Page not found | Nie znaleziono strony</title>\n<meta name="robots" content="noindex">\n'
                '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
                f'<link rel="stylesheet" href="/site.css?v={self.css_surum}">\n</head>\n<body>\n'
                f'<header class="ust"><div class="kap"><a class="logo" href="/">{e(self.ayar["site_adi"])}</a></div></header>\n'
                '<main id="icerik"><div class="kap"><article class="yazi">'
                '<h1>Sayfa bulunamadı</h1><p>Aradığınız sayfa taşınmış ya da hiç yok. <a href="/">Ana sayfaya dönün</a>.</p>'
                '<p lang="en">Page not found. <a href="/en/">Go to the English home page</a>.</p>'
                '<p lang="pl">Nie znaleziono strony. <a href="/pl/">Przejdź do polskiej strony głównej</a>.</p>'
                '</article></div></main>\n</body>\n</html>\n')


def uret(cikti=VARSAYILAN_CIKTI):
    """Siteyi `cikti` klasörüne üretir; üretilen sayfa yollarını döndürür."""
    ayar = ayarlari_oku()
    if ayar.get("onaysiz_tibbi_sayfalar") not in ("noindex", "gizle", "acik"):
        raise IcerikHatasi("ayarlar.json: onaysiz_tibbi_sayfalar 'noindex', 'gizle' ya da 'acik' olmalı")
    sayfalar = tum_sayfalar()
    for s in sayfalar:
        if yayinlanir(s, ayar):
            for alan in ("aciklama", "yayin", "guncelleme"):
                if not s.get(alan):
                    raise IcerikHatasi(f"{s['dosya']}: yayındaki sayfada '{alan}' boş olamaz")
    css = (VARLIK / "site.css").read_bytes()
    site = Site(ayar, sayfalar, hashlib.sha256(css).hexdigest()[:8])

    cikti = Path(cikti)
    if cikti.exists():
        shutil.rmtree(cikti)
    cikti.mkdir(parents=True)

    uretilen = []
    for s in sayfalar:
        if not yayinlanir(s, ayar):
            continue
        hedef = cikti / yol_adresi(s["dil"], s["adres"]).strip("/") / "index.html"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(site.sayfa_html(s), encoding="utf-8")
        uretilen.append(yol_adresi(s["dil"], s["adres"]))

    (cikti / "sitemap.xml").write_text(site.site_haritasi(), encoding="utf-8")
    (cikti / "robots.txt").write_text(site.robots(), encoding="utf-8")
    (cikti / "404.html").write_text(site.bulunamadi(), encoding="utf-8")
    (cikti / "CNAME").write_text(ayar["alan_adi"].split("://", 1)[1].rstrip("/") + "\n", encoding="utf-8")
    (cikti / ".nojekyll").write_text("", encoding="utf-8")
    (cikti / "site.css").write_bytes(css)
    shutil.copy(VARLIK / "favicon.svg", cikti / "favicon.svg")
    for dil in DILLER:
        resim = VARLIK / PAYLASIM_RESMI.format(dil=dil)
        if not resim.exists():
            raise IcerikHatasi(f"{resim.name} yok: önce 'python3 gorsel_uret.py' çalıştırın")
        shutil.copy(resim, cikti / resim.name)
    return uretilen


if __name__ == "__main__":
    try:
        sayfalar = uret()
    except IcerikHatasi as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        sys.exit(1)
    print(f"Site üretildi: {len(sayfalar)} sayfa → docs/")
    for p in sayfalar:
        print("  ", p)
