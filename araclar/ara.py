#!/usr/bin/env python3
"""ara: ikinci beyinde tam metin arama (curve-beyin).

Yalniz Python standart kutuphanesi (SQLite FTS5). Internete cikmaz, dosya yazmaz:
indeks her aramada bellekte kurulur, beyin birkac bin nota kadar bir saniyenin altinda kalir.
Turkce karakterden bagimsizdir: "musteri" yazinca "müşteri" de bulunur.

Kullanim:
  python3 araclar/ara.py "konu kelimeleri"           en ilgili 8 not: yol, baslik, alinti
  python3 araclar/ara.py "fiyat" -n 15 --klasor isletme
  python3 araclar/ara.py "teklif" --hepsi            arsiv ve gecersiz notlar dahil
  python3 araclar/ara.py "konu" --json               makine icin
  python3 araclar/ara.py "konu" --kok /yol/beyin     beyin baska yerdeyse

Kok varsayilani: bu dosyanin bir ust klasoru (araclar/..).
"""
import argparse
import json
import os
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

UZANTILAR = {".md", ".txt"}
AZAMI_BAYT = 500_000
HARIC_AD = {".git", ".claude", ".agents", ".obsidian", "node_modules", "__pycache__", ".venv", "venv"}
ARSIV_AD = {"arsiv", "_arsiv"}
GIZLI_DOSYA = re.compile(r"^(\.env.*|.*(token|secret|credential|password|sifre|api[-_]?key).*)$", re.I)


def _harf(ch):
    ch = {"İ": "i", "I": "i", "ı": "i"}.get(ch, ch)
    return unicodedata.normalize("NFD", ch)[0].lower()[:1] or ch


def katla(s):
    """Turkce guvenli, uzunluk koruyan katlama: İ/I/ı -> i, ü -> u, ş -> s, kucuk harf."""
    return "".join(_harf(ch) for ch in s)


def alinti_bul(metin, kelimeler, genislik=90):
    """Ozgun metinden, ilk eslesen kelimenin cevresinden kisa alinti."""
    k = katla(metin)
    yer = min((i for i in (k.find(w) for w in kelimeler) if i >= 0), default=-1)
    if yer < 0:
        govde = metin.split("\n---", 2)[-1] if metin.startswith("---") else metin
        return " ".join(govde.split())[:genislik * 2]
    bas = max(0, yer - genislik)
    parca = " ".join(metin[bas:yer + genislik].split())
    return ("… " if bas else "") + parca + " …"


def oku(p):
    b = p.read_bytes()
    if b"\x00" in b[:4096]:
        return ""
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1254", errors="replace")


def ust_bilgi(metin):
    """Dosya basindaki --- ... --- blogundan basit anahtar: deger ciftleri."""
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


def baslik_bul(metin, yol):
    for satir in metin.splitlines()[:40]:
        s = satir.strip()
        if s.startswith("#"):
            return s.lstrip("#").strip()
        if s.startswith("name:") or s.startswith("description:"):
            return s.split(":", 1)[1].strip()
    return Path(yol).stem


def tara(kok, hepsi):
    for d, dizinler, dosyalar in os.walk(kok):
        dizinler[:] = [a for a in dizinler
                       if a not in HARIC_AD and (hepsi or a not in ARSIV_AD) and not a.startswith(".")]
        for ad in dosyalar:
            p = Path(d) / ad
            if p.suffix.lower() not in UZANTILAR or GIZLI_DOSYA.match(ad):
                continue
            try:
                boyut = p.stat().st_size
            except OSError:
                continue
            if 0 < boyut <= AZAMI_BAYT:
                yield p


def indeks_kur(kok, hepsi):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE VIRTUAL TABLE belge USING fts5(yol UNINDEXED, yolmetin, baslik, govde, "
              "durum UNINDEXED, ozgun UNINDEXED, tokenize='unicode61 remove_diacritics 2')")
    for p in tara(kok, hepsi):
        try:
            metin = oku(p)
        except OSError:
            continue
        if not metin.strip():
            continue
        rel = p.relative_to(kok).as_posix()
        durum = ust_bilgi(metin).get("durum", "")
        if not hepsi and katla(durum).startswith("gecersiz"):
            continue
        c.execute("INSERT INTO belge VALUES (?,?,?,?,?,?)",
                  (rel, katla(re.sub(r"[/_.\-]+", " ", rel)), katla(baslik_bul(metin, rel)), katla(metin),
                   durum, metin))
    return c


def kelimeler_al(metin):
    return [k for k in re.findall(r"\w+", katla(metin)) if len(k) > 1]


def sorgu_kur(kelimeler):
    # Kelime basi eslesme (musteri -> musteriler); cok kelime gecen ustte, bm25 siralar.
    return " OR ".join(f'"{k}"*' for k in kelimeler)


def ara(kok, metin, n, klasor, hepsi):
    kelimeler = kelimeler_al(metin)
    if not kelimeler:
        return []
    c = indeks_kur(kok, hepsi)
    q = sorgu_kur(kelimeler)
    satirlar = c.execute(
        "SELECT yol, baslik, ozgun, durum, bm25(belge, 0, 4.0, 6.0, 1.0) AS puan "
        "FROM belge WHERE belge MATCH ? ORDER BY puan LIMIT ?",
        (q, n * 4 if klasor else n)).fetchall()
    sonuc = []
    for yol, baslik, ozgun, durum, puan in satirlar:
        if klasor and not yol.startswith(klasor.strip("/") + "/"):
            continue
        sonuc.append({"yol": yol, "baslik": baslik, "alinti": alinti_bul(ozgun, kelimeler),
                      "durum": durum or "", "puan": round(-puan, 2)})
        if len(sonuc) >= n:
            break
    return sonuc


def main():
    ap = argparse.ArgumentParser(description="İkinci beyinde arama (curve-beyin)")
    ap.add_argument("sorgu", nargs="+")
    ap.add_argument("-n", type=int, default=8, help="en çok kaç sonuç (8)")
    ap.add_argument("--klasor", help="yalnız bu klasörde ara (ör. musteriler)")
    ap.add_argument("--hepsi", action="store_true", help="arşiv ve geçersiz notlar dahil")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--kok", help="beyin klasörü (varsayılan: araclar/..)")
    a = ap.parse_args()
    kok = Path(a.kok).expanduser().resolve() if a.kok else Path(__file__).resolve().parents[1]
    if not kok.is_dir():
        sys.exit(f"beyin klasörü yok: {kok}")
    sonuc = ara(kok, " ".join(a.sorgu), a.n, a.klasor, a.hepsi)
    if a.json:
        print(json.dumps(sonuc, ensure_ascii=False, indent=1))
        return
    if not sonuc:
        print("sonuç yok")
        return
    for s in sonuc:
        isaret = f"  ({s['durum']})" if s["durum"] and not katla(s["durum"]).startswith("gecerli") else ""
        print(f"{s['yol']}{isaret}\n  {s['alinti']}\n")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    main()
