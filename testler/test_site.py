"""AndroGuide otomatik kontrolleri.  Çalıştırma:  python3 -m unittest discover testler"""
import json
import re
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
import build  # noqa: E402


class Ayristirici(HTMLParser):
    def __init__(self):
        super().__init__()
        self.etiketler = []
        self.h1 = 0
        self.linkler = []
        self.baslik = ""
        self._baslikta = False
        self._head = False
        self.metin = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.etiketler.append((tag, a))
        if tag == "h1":
            self.h1 += 1
        if tag == "a" and "href" in a:
            self.linkler.append(a["href"])
        if tag == "link" and a.get("rel") in ("stylesheet", "icon"):
            self.linkler.append(a["href"])
        if tag == "head":
            self._head = True
        # Sayfa başlığı yalnızca <head> içindeki <title>; çizimlerin <svg><title>'ı sayılmaz
        self._baslikta = tag == "title" and self._head

    def handle_endtag(self, tag):
        if tag == "title":
            self._baslikta = False
        if tag == "head":
            self._head = False

    def handle_data(self, data):
        if self._baslikta:
            self.baslik += data
        self.metin.append(data)

    def meta(self, ad=None, ozellik=None):
        for tag, a in self.etiketler:
            if tag == "meta" and ((ad and a.get("name") == ad) or (ozellik and a.get("property") == ozellik)):
                return a.get("content")
        return None

    def linkrel(self, rel):
        return [a for tag, a in self.etiketler if tag == "link" and a.get("rel") == rel]


def sayfa_dili(adres):
    for dil in build.DILLER:
        if build.ON_EK[dil] != "/" and adres.startswith(build.ON_EK[dil]):
            return dil
    return build.DILLER[0]


def ayristir(yol):
    p = Ayristirici()
    p.feed(yol.read_text(encoding="utf-8"))
    return p


class SiteTestleri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._gecici = tempfile.TemporaryDirectory()
        cls.cikti = Path(cls._gecici.name) / "site"
        cls.adresler = build.uret(cls.cikti)
        cls.ayar = build.ayarlari_oku()
        cls.sayfalar = {a: ayristir(cls.cikti / a.strip("/") / "index.html") for a in cls.adresler}

    @classmethod
    def tearDownClass(cls):
        cls._gecici.cleanup()

    def test_istenen_sayfalar_yayinda(self):
        for adres in ["/", "/penis-boyu/", "/normal-penis-boyu/", "/tibbi-uyari/",
                      "/en/", "/en/penis-size/", "/en/average-penis-size/", "/en/medical-disclaimer/",
                      "/pl/", "/pl/rozmiar-penisa/", "/pl/przecietny-rozmiar-penisa/", "/pl/zastrzezenia-medyczne/"]:
            self.assertIn(adres, self.adresler)

    def test_taslaklar_disari_cikmaz(self):
        for s in build.tum_sayfalar():
            if s["durum"] == "taslak":
                adres = build.yol_adresi(s["dil"], s["adres"])
                self.assertNotIn(adres, self.adresler, s["dosya"])
                self.assertFalse((self.cikti / adres.strip("/")).exists(), s["dosya"])
                self.assertNotIn(adres, (self.cikti / "sitemap.xml").read_text())
                for p in self.sayfalar.values():
                    self.assertNotIn(adres, p.linkler, f"taslağa link var: {adres}")

    def test_seo_etiketleri(self):
        for adres, p in self.sayfalar.items():
            with self.subTest(adres=adres):
                self.assertEqual(p.h1, 1, "tam bir h1 olmalı")
                self.assertTrue(10 <= len(p.baslik) <= 65, f"başlık uzunluğu {len(p.baslik)}")
                aciklama = p.meta(ad="description")
                self.assertTrue(aciklama and 70 <= len(aciklama) <= 165, f"açıklama uzunluğu {len(aciklama or '')}")
                kanonik = p.linkrel("canonical")
                self.assertEqual(len(kanonik), 1)
                self.assertEqual(kanonik[0]["href"], self.ayar["alan_adi"] + adres)
                self.assertTrue(p.meta(ad="viewport"))
                self.assertTrue(p.meta(ozellik="og:title"))
                resim = p.meta(ozellik="og:image")
                self.assertTrue(resim and resim.startswith("https://androguide.com/paylasim-"), resim)
                self.assertTrue((self.cikti / resim.rsplit("/", 1)[1]).exists(), resim)

    def test_basliklar_benzersiz(self):
        basliklar = [p.baslik for p in self.sayfalar.values()]
        self.assertEqual(len(basliklar), len(set(basliklar)))

    def test_html_dili(self):
        for adres, p in self.sayfalar.items():
            dil = [a for t, a in p.etiketler if t == "html"][0]["lang"]
            self.assertEqual(dil, sayfa_dili(adres), adres)

    def test_site_ici_linkler_kirik_degil(self):
        for adres, p in self.sayfalar.items():
            for href in p.linkler:
                if href.startswith(("http://", "https://", "mailto:")) or href.startswith("#"):
                    continue
                yol = href.split("#")[0].split("?")[0]
                hedef = self.cikti / yol.strip("/")
                if yol.endswith("/"):
                    hedef = hedef / "index.html"
                with self.subTest(sayfa=adres, link=href):
                    self.assertTrue(hedef.exists())

    def test_tibbi_uyari_her_sayfada(self):
        for adres, p in self.sayfalar.items():
            dil = sayfa_dili(adres)
            self.assertIn(build.UI[dil]["alt_uyari"], "".join(p.metin), adres)

    def test_onaysiz_tibbi_sayfalar_kurala_uyar(self):
        kural = self.ayar["onaysiz_tibbi_sayfalar"]
        harita = (self.cikti / "sitemap.xml").read_text()
        for s in build.tum_sayfalar():
            adres = build.yol_adresi(s["dil"], s["adres"])
            if s["durum"] != "yayinda" or not build.onay_bekliyor(s):
                continue
            with self.subTest(adres=adres):
                if kural == "gizle":
                    self.assertNotIn(adres, self.adresler)
                elif kural == "noindex":
                    self.assertIn("noindex", self.sayfalar[adres].meta(ad="robots") or "")
                    self.assertNotIn(f"<loc>{self.ayar['alan_adi']}{adres}</loc>", harita)

    def test_hreflang_karsilikli(self):
        for adres, p in self.sayfalar.items():
            for alt in p.linkrel("alternate"):
                if alt["hreflang"] == "x-default":
                    continue
                hedef = alt["href"].replace(self.ayar["alan_adi"], "")
                self.assertIn(hedef, self.sayfalar, f"{adres} → {hedef}")
                geri = [a["href"] for a in self.sayfalar[hedef].linkrel("alternate")]
                self.assertIn(self.ayar["alan_adi"] + adres, geri)

    def test_her_dilde_ayni_sayfa_grubu(self):
        """Yayındaki her sayfa üç dilde de var ve birbirine bağlı (dil menüsü + hreflang)."""
        for adres, p in self.sayfalar.items():
            with self.subTest(adres=adres):
                diller = {a["hreflang"] for a in p.linkrel("alternate")}
                self.assertEqual(diller, set(build.DILLER) | {"x-default"})
                menu = [a for t, a in p.etiketler if t == "a" and a.get("hreflang")]
                self.assertEqual([a["hreflang"] for a in menu], list(build.DILLER))
                alt = {a["hreflang"]: a["href"].replace(self.ayar["alan_adi"], "")
                       for a in p.linkrel("alternate")}
                for a in menu:
                    self.assertEqual(a["href"], alt[a["hreflang"]], "dil menüsü karşılık sayfaya gitmeli")
                    self.assertEqual(sayfa_dili(a["href"]), a["hreflang"])

    def test_site_haritasi_ve_robots(self):
        harita = (self.cikti / "sitemap.xml").read_text()
        for loc in re.findall(r"<loc>(.*?)</loc>", harita):
            adres = loc.replace(self.ayar["alan_adi"], "")
            self.assertIn(adres, self.sayfalar, loc)
            self.assertNotIn("noindex", self.sayfalar[adres].meta(ad="robots") or "")
        for dil in build.DILLER:
            self.assertIn(f"<loc>{self.ayar['alan_adi']}{build.ON_EK[dil]}</loc>", harita)
        self.assertEqual(len(re.findall("<loc>", harita)), len(self.adresler))
        robots = (self.cikti / "robots.txt").read_text()
        self.assertIn(f"Sitemap: {self.ayar['alan_adi']}/sitemap.xml", robots)
        self.assertNotIn("Disallow: /\n", robots)

    def test_alan_adi_dosyasi(self):
        self.assertEqual((self.cikti / "CNAME").read_text().strip(), "androguide.com")
        self.assertTrue((self.cikti / ".nojekyll").exists())
        self.assertTrue((self.cikti / "404.html").exists())

    def test_yer_tutucu_ve_firma_adi_yok(self):
        for adres, p in self.sayfalar.items():
            metin = "".join(p.metin)
            self.assertNotRegex(metin, r"\[[A-ZÇĞİÖŞÜ ]{4,}\]", adres)
            self.assertNotIn("Vellorian", metin, adres)
            self.assertNotIn("Kral", metin, adres)

    def test_yapisal_veri_gecerli_json(self):
        for adres in self.adresler:
            kaynak = (self.cikti / adres.strip("/") / "index.html").read_text(encoding="utf-8")
            for blok in re.findall(r'<script type="application/ld\+json">(.*?)</script>', kaynak, re.S):
                json.loads(blok)

    def test_yayindaki_docs_guncel(self):
        """docs/ klasörü, içerikten yeni üretilmiş siteyle aynı olmalı (build.py çalıştırılmayı unutulmasın)."""
        docs = KOK / "docs"
        if not docs.exists():
            self.skipTest("docs/ yok")
        uretilen = {p.relative_to(self.cikti): p.read_bytes() for p in self.cikti.rglob("*") if p.is_file()}
        mevcut = {p.relative_to(docs): p.read_bytes() for p in docs.rglob("*") if p.is_file()}
        self.assertEqual(sorted(uretilen), sorted(mevcut), "docs/ eski: python3 build.py çalıştırın")
        for yol, icerik in uretilen.items():
            self.assertEqual(icerik, mevcut[yol], f"docs/{yol} eski: python3 build.py çalıştırın")


class KuralTestleri(unittest.TestCase):
    def _uret(self, kural):
        ayar = build.ayarlari_oku()
        ayar["onaysiz_tibbi_sayfalar"] = kural
        with tempfile.TemporaryDirectory() as d, mock.patch.object(build, "ayarlari_oku", return_value=ayar):
            return build.uret(Path(d) / "site")

    def test_gizle_modunda_onaysiz_tibbi_sayfa_cikmaz(self):
        adresler = self._uret("gizle")
        self.assertNotIn("/normal-penis-boyu/", adresler)
        self.assertNotIn("/penis-boyu/", adresler)
        self.assertIn("/", adresler)

    def test_acik_modunda_hepsi_cikar(self):
        self.assertIn("/normal-penis-boyu/", self._uret("acik"))

    def test_hatali_bilgi_blogu_yakalanir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "bozuk.html"
            yol.write_text("<!-- { bozuk json -->\n<p>x</p>", encoding="utf-8")
            with self.assertRaises(build.IcerikHatasi):
                build.sayfa_oku(yol, "tr")

    def test_karsilik_eski_bicim_yakalanir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "eski.html"
            bilgi = {"adres": "x", "tur": "sayfa", "durum": "yayinda", "tibbi": False, "baslik": "x",
                     "seo_baslik": "x", "aciklama": "x", "karsilik": "y"}
            yol.write_text("<!--" + json.dumps(bilgi) + "-->", encoding="utf-8")
            with self.assertRaises(build.IcerikHatasi):
                build.sayfa_oku(yol, "tr")


if __name__ == "__main__":
    unittest.main()
