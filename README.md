# AndroGuide

Erkek sağlığı bilgi sitesi — https://androguide.com

## Klasörler

| Klasör / dosya | Ne işe yarar |
| --- | --- |
| `icerik/tr/`, `icerik/en/` | Sayfaların yazıları. Her dosyanın en üstünde başlık, açıklama, adres gibi bilgiler var. |
| `ayarlar.json` | Site adı, alan adı, ana sayfadaki konular, ürolog onayı kuralı. |
| `varliklar/` | Görünüm (renk, yazı tipi) ve site simgesi. |
| `build.py` | Yazılardan siteyi üretir. |
| `docs/` | Üretilmiş site. GitHub Pages burayı yayınlar. Elle değiştirmeyin. |
| `testler/` | Otomatik kontroller. |

## Yeni yazı yayına alma

1. `icerik/tr/` içindeki taslak dosyayı açın (ör. `penis-boyu-nasil-olculur.html`), metni yazın.
2. Bilgi bloğunda `aciklama`, `yayin`, `guncelleme` alanlarını doldurun, `"durum": "yayinda"` yapın.
3. Ürolog okuduysa `"uroloji_onayi": true` yapın (isterseniz `kontrol_eden` alanına adını yazın).
4. İngilizcesi için aynısını `icerik/en/` içinde yapın.
5. `python3 build.py` → `python3 -m unittest discover testler` → kaydedip GitHub'a gönderin.

## Ürolog onayı

`ayarlar.json` içindeki `onaysiz_tibbi_sayfalar` ayarı, onayı olmayan tıbbi sayfalara ne olacağını belirler:

- `noindex`: yayında ama Google'da görünmez, site haritasında yok.
- `gizle`: hiç yayınlanmaz.
- `acik`: normal yayınlanır.
