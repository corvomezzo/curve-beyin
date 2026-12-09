#!/usr/bin/env python3
"""Uctan uca test: sablonlardan gecici beyin kur, ara ve bakim betiklerini dene.

  python3 araclar/test_araclar.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

DEPO = Path(__file__).resolve().parents[1]
PY = sys.executable


def calistir(*arg):
    r = subprocess.run([PY, *arg], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, f"{arg} -> {r.returncode}\n{r.stderr}"
    return r.stdout


def main():
    with tempfile.TemporaryDirectory() as t:
        beyin = Path(t) / "beyin"
        calistir(str(DEPO / "araclar/kur.py"), "--hedef", str(beyin), "--ajan", "Test")
        beklenen = ["AGENTS.md", "CLAUDE.md", "kimlik.md", "ben/CONTEXT.md", "isletme/CONTEXT.md",
                    "musteriler/_index.md", "komuta/acik-isler.md", "hafiza/son-oturum.md",
                    "bilgi/curve-beyin-kurulumu.md", "beceriler/beyin/SKILL.md",
                    "beceriler/roportaj/SKILL.md", "beceriler/karar-karti/SKILL.md",
                    "beceriler/sabah-raporu/SKILL.md", "beceriler/beyin-bakim/SKILL.md",
                    "araclar/ara.py", "araclar/bakim.py"]
        for b in beklenen:
            assert (beyin / b).is_file(), f"eksik: {b}"
        assert "{{AJAN}}" not in (beyin / "bilgi/curve-beyin-kurulumu.md").read_text(encoding="utf-8")

        # Var olan dosya ezilmez
        (beyin / "ben/tercihler.md").write_text("kullanıcı yazdı\n", encoding="utf-8")
        calistir(str(DEPO / "araclar/kur.py"), "--hedef", str(beyin))
        assert (beyin / "ben/tercihler.md").read_text(encoding="utf-8") == "kullanıcı yazdı\n"

        # Turkce katlama: sapkasiz sorgu sapkali notu bulur
        (beyin / "bilgi/fiyat-listesi.md").write_text(
            "---\ntur: karar\ndurum: gecerli\n---\n# Fiyat listesi\nMüşteri başına aylık ücret İstanbul için 5000 TL.\n",
            encoding="utf-8")
        (beyin / "bilgi/eski-fiyat.md").write_text(
            "---\ndurum: gecersiz\nyerine: fiyat-listesi.md\n---\n# Eski fiyat\nmüşteri ücret 3000 TL\n",
            encoding="utf-8")
        ara = str(beyin / "araclar/ara.py")
        s = json.loads(calistir(ara, "musteri ucret istanbul", "--json"))
        assert s and s[0]["yol"] == "bilgi/fiyat-listesi.md", s
        assert "Müşteri" in s[0]["alinti"], s[0]
        assert all(x["yol"] != "bilgi/eski-fiyat.md" for x in s), "geçersiz not aramaya girmemeli"
        s = json.loads(calistir(ara, "ucret", "--hepsi", "--json"))
        assert any(x["yol"] == "bilgi/eski-fiyat.md" for x in s)
        s = json.loads(calistir(ara, "kurulum", "--json"))
        assert any(x["yol"] == "bilgi/curve-beyin-kurulumu.md" for x in s), s

        # Bakim: kimlik bos, tekrar-bak gelmis, kural dosyasi eksik
        (beyin / "bilgi/tekrar.md").write_text("---\ndurum: gecerli\ntekrar-bak: 260101\n---\n# x\n",
                                                 encoding="utf-8")
        (beyin / "projeler/261201-deneme").mkdir()
        b = json.loads(calistir(str(beyin / "araclar/bakim.py"), "--json"))
        assert b["kimlik_bos"] == ["kimlik.md"], b
        assert any("bilgi/tekrar.md" in x for x in b["tekrar_bak"]), b
        assert "projeler/261201-deneme" in b["kural_eksik"], b
        (beyin / "musteriler/yilmaz-ailesi").mkdir()
        b = json.loads(calistir(str(beyin / "araclar/bakim.py"), "--json"))
        assert "musteriler/yilmaz-ailesi" not in b["kural_eksik"], "musteri klasoru yanlis alarm"
        assert any(x.startswith("kimlik.md") for x in b["yer_tutucu"]), b["yer_tutucu"]
        assert not any(x.startswith("beceriler/") for x in b["yer_tutucu"])
        assert not b["baslik_eksik"], b["baslik_eksik"]
        assert not b["kural_buyuk"], b["kural_buyuk"]
        print(calistir(str(beyin / "araclar/bakim.py")))
    print("TEST GEÇTİ")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    main()
