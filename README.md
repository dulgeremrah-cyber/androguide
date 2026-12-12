# AndroGuide

Erkek sağlığı bilgi sitesi — https://androguide.com

Diller: Türkçe (`/`), İngilizce (`/en/`), Lehçe (`/pl/`).

## Klasörler

| Klasör / dosya | Ne işe yarar |
| --- | --- |
| `icerik/tr/`, `icerik/en/`, `icerik/pl/` | Sayfaların yazıları. Her dosyanın en üstünde başlık, açıklama, adres gibi bilgiler var. `karsilik` alanı aynı sayfanın diğer dillerdeki adreslerini verir (ör. `{"en": "average-penis-size", "pl": "przecietny-rozmiar-penisa"}`). |
| `ayarlar.json` | Site adı, alan adı, ana sayfadaki konular, ürolog onayı kuralı. |
| `varliklar/` | Görünüm (renk, yazı tipi) ve site simgesi. |
| `build.py` | Yazılardan siteyi üretir. |
| `docs/` | Üretilmiş site. GitHub Pages burayı yayınlar. Elle değiştirmeyin. |
| `testler/` | Otomatik kontroller. |

## Yeni yazı yayına alma

1. `icerik/tr/` içindeki taslak dosyayı açın (ör. `penis-boyu-nasil-olculur.html`), metni yazın.
2. Bilgi bloğunda `aciklama`, `yayin`, `guncelleme` alanlarını doldurun, `"durum": "yayinda"` yapın.
3. Ürolog okuduysa `"uroloji_onayi": true` yapın (isterseniz `kontrol_eden` alanına adını yazın).
4. İngilizcesi (`icerik/en/`) ve Lehçesi (`icerik/pl/`) için aynısını yapın.
5. `python3 build.py` → `python3 -m unittest discover testler` → kaydedip GitHub'a gönderin.

## Ürolog onayı

`ayarlar.json` içindeki `onaysiz_tibbi_sayfalar` ayarı, onayı olmayan tıbbi sayfalara ne olacağını belirler:

- `noindex`: yayında ama Google'da görünmez, site haritasında yok.
- `gizle`: hiç yayınlanmaz.
- `acik`: normal yayınlanır.

## Görseller
- Ana sayfa çizimi `build.py` içindeki `VITRIN_CIZIM`'dir.
- Link önizleme resimleri (`varliklar/paylasim-tr.png` vb., 1200×630) `python3 gorsel_uret.py` ile Google Chrome kullanılarak üretilir. Ana sayfa başlığı veya slogan değişirse yeniden çalıştırın, sonra `python3 build.py`.
- Yazı içi şemalar ve grafikler içerik dosyasında `<figure class="sema">` içinde duran SVG çizimleridir; fotoğraf kullanılmaz.
