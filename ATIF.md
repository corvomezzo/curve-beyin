# Atıf

curve-beyin, **Avenox İkinci Beyin** projesinden ilham alır.

- Proje: https://github.com/avenoxai/avenoxbeyin
- Sahibi: Avenox
- Lisans: MIT
- İncelenen sürüm: 3.22.0 (Aralık 2026)

## Avenox'tan uyarlanan fikirler

| Fikir | Avenox'taki karşılığı | curve-beyin'deki hali |
|---|---|---|
| Notun yaşam döngüsü | Yapılı not alanları: durum, yerine geçtiği not, tekrar bakılacak tarih | `durum`, `yerine`, `tekrar-bak` alanları; `ara.py` geçersiz notu atlar, `bakim.py` tarihi geleni listeler |
| Aranabilir yerel hafıza | Vault dışında SQLite indeks, `context "konu"` | `araclar/ara.py`: SQLite FTS5, Türkçe karakterden bağımsız, bellekte kurulur |
| Onaysız yazmayan bakım | Rüya: tekrarlanan düzeltmeyi kural adayına çevirir, onaysız yazmaz | `beyin-bakim` becerisi ve `hafiza/kural-adaylari.md` |
| Tek giriş noktası | Yakala: kaynaklar tek gelen kutusuna | `gelen-kutusu/` ve "gelen kutusunu işle" kuralı |
| Tek mesajla kurulum | `beyin.md`yi oku, kur | `curve-beyin.md`yi oku, kur |
| Kullanıcı dosyasına saygı | Elle değişen dosyayı ezmez, çakışmayı bildirir | Kurulum ve güncelleme yalnız eksik dosyayı yazar |

curve-beyin'deki kod ve metinler sıfırdan yazılmıştır; Avenox'un kaynak kodu kopyalanmamıştır.
Yine de fikir kaynağına saygı olarak Avenox'un lisans metni aşağıdadır.

## Avenox İkinci Beyin lisansı

```text
MIT License

Copyright (c) 2026 Avenox

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
