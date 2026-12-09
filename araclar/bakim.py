#!/usr/bin/env python3
"""bakim: ikinci beynin haftalik saglik kontrolu (curve-beyin).

Yalniz okur, hicbir dosyayi degistirmez ya da silmez. Bulduklarini Markdown olarak yazar;
asistan bunu komuta/raporlar/YYAAGG-bakim.md olarak kaydeder ve kullaniciya sorar.

Kontroller:
  - tekrar-bak tarihi gelmis notlar
  - durum: gecersiz olup yerine: gostermeyen notlar
  - CONTEXT.md'si olmayan klasorler, 8 KB'i asan kural dosyalari
  - kural dosyasinda eksik zorunlu basliklar
  - 14 gunden eski acik isler, islenmemis gelen kutusu
  - kimlik.md hala bos mu (roportaj yapilmamis), doldurulmamis {{...}} yer tutucular

Kullanim:
  python3 araclar/bakim.py                 rapor (Markdown)
  python3 araclar/bakim.py --json
  python3 araclar/bakim.py --kok /yol/beyin
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

HARIC_AD = {".git", ".claude", ".agents", ".obsidian", "node_modules", "__pycache__", ".venv", "venv",
            "arsiv", "_arsiv", "_sablon", "raporlar", "oturumlar"}
KURAL_SINIRI = 8 * 1024
BASLIKLAR = ["Amaç", "Nereye ne konur", "Kurallar", "Dokunulmayacaklar", "Bağlantılar"]
ACIK_IS_GUN = 14
GELEN_KUTUSU_GUN = 7


def tarih_coz(s):
    """YYAAGG ya da YYYY-AA-GG."""
    s = s.strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return dt.date(int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r"^(\d{2})(\d{2})(\d{2})\b", s)
    if m:
        try:
            return dt.date(2000 + int(m[1]), int(m[2]), int(m[3]))
        except ValueError:
            return None
    return None


def ust_bilgi(metin):
    if not metin.startswith("---"):
        return {}
    son = metin.find("\n---", 3)
    if son == -1:
        return {}
    alanlar = {}
    for satir in metin[3:son].splitlines():
        if ":" in satir:
            k, v = satir.split(":", 1)
            alanlar[k.strip().lower()] = v.strip()
    return alanlar


def oku(p):
    try:
        return p.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return ""


def denetle(kok, bugun):
    bulgu = {k: [] for k in ("tekrar_bak", "yerinesiz_gecersiz", "kural_eksik", "kural_buyuk",
                             "baslik_eksik", "eski_acik_is", "gelen_kutusu", "kimlik_bos", "yer_tutucu")}
    for d, dizinler, dosyalar in os.walk(kok):
        dizinler[:] = sorted(a for a in dizinler if a not in HARIC_AD and not a.startswith("."))
        dp = Path(d)
        rel_d = dp.relative_to(kok).as_posix()
        # Kok AGENTS.md ile yonetilir; beceri klasorleri SKILL.md ile.
        # Kural dosyasi beklenen yerler: kok alti klasorler ve projeler/<proje>.
        # musteriler/<ad> musteriler/CONTEXT.md ile yonetilir.
        ust = rel_d.split("/")[0]
        if rel_d != "." and ust not in ("beceriler", "araclar") and (
                rel_d.count("/") == 0 or (ust == "projeler" and rel_d.count("/") == 1)):
            if "CONTEXT.md" not in dosyalar and "CLAUDE.md" not in dosyalar:
                bulgu["kural_eksik"].append(rel_d)
        for ad in dosyalar:
            if not ad.endswith(".md"):
                continue
            p = dp / ad
            rel = p.relative_to(kok).as_posix()
            metin = oku(p)
            if ad == "CONTEXT.md":
                boyut = len(metin.encode("utf-8"))
                if boyut > KURAL_SINIRI:
                    bulgu["kural_buyuk"].append(f"{rel} ({boyut // 1024} KB)")
                eksik = [b for b in BASLIKLAR if not re.search(rf"^##\s+{re.escape(b)}\s*$", metin, re.M)]
                if eksik:
                    bulgu["baslik_eksik"].append(f"{rel}: {', '.join(eksik)}")
            ub = ust_bilgi(metin)
            durum = ub.get("durum", "").lower()
            if durum.startswith("gecersiz") and not ub.get("yerine"):
                bulgu["yerinesiz_gecersiz"].append(rel)
            if "tekrar-bak" in ub and not durum.startswith("gecersiz"):
                t = tarih_coz(ub["tekrar-bak"])
                if t and t <= bugun:
                    bulgu["tekrar_bak"].append(f"{rel} (tarih {ub['tekrar-bak']})")
            if not rel.startswith("beceriler/") and re.search(r"\{\{[A-Z_]+\}\}", metin):
                bulgu["yer_tutucu"].append(f"{rel}: " + ", ".join(sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", metin)))))
            if rel == "kimlik.md" and durum == "bos":
                bulgu["kimlik_bos"].append(rel)

    acik = kok / "komuta" / "acik-isler.md"
    metin = oku(acik)
    if metin:
        ust = metin.split("## Kapananlar")[0]
        for satir in ust.splitlines():
            hucre = [h.strip() for h in satir.strip().strip("|").split("|")]
            if len(hucre) >= 5 and hucre[0] not in ("#", "") and not set(hucre[0]) <= {"-"}:
                eklendi = tarih_coz(hucre[4])
                if eklendi and (bugun - eklendi).days > ACIK_IS_GUN:
                    bulgu["eski_acik_is"].append(f"#{hucre[0]} {hucre[1]} (eklendi {hucre[4]})")

    gk = kok / "gelen-kutusu"
    if gk.is_dir():
        for p in sorted(gk.iterdir()):
            if p.name == "CONTEXT.md" or p.name.startswith("."):
                continue
            gun = (bugun - dt.date.fromtimestamp(p.stat().st_mtime)).days
            if gun >= GELEN_KUTUSU_GUN:
                bulgu["gelen_kutusu"].append(f"{p.name} ({gun} gün)")
    return bulgu


ETIKET = {
    "kimlik_bos": "Röportaj yapılmamış (kimlik.md boş)",
    "yer_tutucu": "Doldurulmamış yer tutucular (röportajda sorulacak)",
    "tekrar_bak": "Tekrar bakma tarihi gelen notlar",
    "yerinesiz_gecersiz": "Geçersiz ama yerine bir şey göstermeyen notlar",
    "eski_acik_is": f"{ACIK_IS_GUN} günden eski açık işler",
    "gelen_kutusu": f"{GELEN_KUTUSU_GUN} gündür işlenmemiş gelen kutusu",
    "kural_eksik": "Kural dosyası (CONTEXT.md) olmayan klasörler",
    "kural_buyuk": "8 KB'ı aşan kural dosyaları",
    "baslik_eksik": "Zorunlu başlığı eksik kural dosyaları",
}


def rapor(bulgu, bugun):
    satir = [f"# Beyin bakımı: {bugun.strftime('%y%m%d')}", ""]
    toplam = sum(len(v) for v in bulgu.values())
    if not toplam:
        satir.append("Her şey yolunda, bakım gerektiren bir şey bulunmadı.")
        return "\n".join(satir)
    satir.append(f"{toplam} bulgu. Hiçbir dosya değiştirilmedi.")
    for k, etiket in ETIKET.items():
        if bulgu[k]:
            satir += ["", f"## {etiket} ({len(bulgu[k])})"] + [f"- {x}" for x in bulgu[k]]
    return "\n".join(satir)


def main():
    ap = argparse.ArgumentParser(description="İkinci beyin bakım kontrolü (curve-beyin)")
    ap.add_argument("--kok", help="beyin klasörü (varsayılan: araclar/..)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--bugun", help="test için tarih, YYYY-AA-GG")
    a = ap.parse_args()
    kok = Path(a.kok).expanduser().resolve() if a.kok else Path(__file__).resolve().parents[1]
    if not kok.is_dir():
        sys.exit(f"beyin klasörü yok: {kok}")
    bugun = tarih_coz(a.bugun) if a.bugun else dt.date.today()
    bulgu = denetle(kok, bugun)
    print(json.dumps(bulgu, ensure_ascii=False, indent=1) if a.json else rapor(bulgu, bugun))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    main()
