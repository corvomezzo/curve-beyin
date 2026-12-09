#!/usr/bin/env python3
"""kur: curve-beyin.md icindeki sablonlardan beyin klasorunu yazar (depoyu klonlayanlar icin).

Asistan kurulumu kendisi yapar; bu betik ayni isi elle ya da testte yapmak icindir.
Yalniz EKSIK dosyalari yazar, var olan dosyaya dokunmaz. Yer tutuculardan yalniz
{{KURULUM_TARIHI}}, {{BEYIN_YOLU}} ve {{AJAN}} doldurulur; gerisi roportajda dolar.

Kullanim:
  python3 araclar/kur.py --hedef ~/beyin [--ajan "Hermes Agent"] [--plan]
"""
import argparse
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

DEPO = Path(__file__).resolve().parents[1]
BOS_KLASORLER = ["musteriler/_arsiv", "projeler/_arsiv", "hafiza/oturumlar", "komuta/raporlar",
                 "bilgi", "gelen-kutusu", "arsiv"]
BLOK = re.compile(r"^DOSYA: (\S+)\n````[a-z]*\n(.*?)\n````$", re.M | re.S)


def sablonlar(tarif):
    metin = tarif.read_text(encoding="utf-8")
    bolum = metin.split("\n# Şablonlar\n", 1)
    if len(bolum) != 2:
        sys.exit("curve-beyin.md içinde '# Şablonlar' bölümü yok")
    return [(m[1], m[2] + "\n") for m in BLOK.finditer(bolum[1])]


def main():
    ap = argparse.ArgumentParser(description="curve-beyin şablonlarından beyin klasörü kur")
    ap.add_argument("--hedef", required=True)
    ap.add_argument("--ajan", default="(belirtilmedi)")
    ap.add_argument("--tarif", default=str(DEPO / "curve-beyin.md"))
    ap.add_argument("--plan", action="store_true", help="yalnız ne yazılacağını göster")
    a = ap.parse_args()
    hedef = Path(a.hedef).expanduser().resolve()
    degerler = {"{{KURULUM_TARIHI}}": dt.date.today().strftime("%y%m%d"),
                "{{BEYIN_YOLU}}": str(hedef), "{{AJAN}}": a.ajan}
    yazilan, atlanan = [], []
    for yol, icerik in sablonlar(Path(a.tarif)):
        p = hedef / yol
        if p.exists():
            atlanan.append(yol)
            continue
        yazilan.append(yol)
        if a.plan:
            continue
        for k, v in degerler.items():
            icerik = icerik.replace(k, v)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(icerik, encoding="utf-8", newline="\n")
    if not a.plan:
        for k in BOS_KLASORLER:
            (hedef / k).mkdir(parents=True, exist_ok=True)
        araclar = hedef / "araclar"
        araclar.mkdir(exist_ok=True)
        for ad in ("ara.py", "bakim.py"):
            if not (araclar / ad).exists() and (DEPO / "araclar" / ad) != (araclar / ad):
                shutil.copy2(DEPO / "araclar" / ad, araclar / ad)
    print(f"{'Yazılacak' if a.plan else 'Yazıldı'}: {len(yazilan)} dosya → {hedef}")
    for y in atlanan:
        print(f"  dokunulmadı (zaten var): {y}")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    main()
