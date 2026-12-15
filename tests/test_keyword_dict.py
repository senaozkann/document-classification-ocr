import pytest

import keyword_dict as K


def test_levenshtein_ve_benzerlik():
    assert K.levenshtein("totai", "total") == 1
    assert K.similarity("Totai", "total") == pytest.approx(0.8)
    assert K.similarity("", "") == 1.0


@pytest.mark.parametrize("kelime, durum, sonuc", [
    ("invoice", "tam eşleşme", "invoice"),
    ("Totai", "düzeltildi", "total"),          # OCR: l → i
    ("Amty", "düzeltildi", "amt"),             # SROIE fişi
    ("xyzq", "unknown", "unknown"),            # hiçbir kelimeye %50'den fazla benzemiyor
])
def test_fatura_sozlugu(kelime, durum, sonuc):
    r = K.match_word(kelime, "invoice")
    assert (r["durum"], r["sonuc"]) == (durum, sonuc)


def test_gercek_kelime_bozulmaz():
    # ilk sürümde "department" → "payment" oluyordu; ana sözlük kontrolü bunu engelliyor
    assert K.match_word("department", "invoice")["durum"] == "ana sözlükte var"


def test_kisa_kelimede_esik_yuksek():
    # ≤ 4 harfte 1 harf fark %75 eder; "pre" → "price" olmamalı
    assert K.match_word("pre", "invoice")["sonuc"] != "price"


def test_metin_duzeltme_buyuk_harfi_korur():
    text, log = K.correct_text("TOTAI 193.00\nTotai: 5", "invoice")
    assert text.splitlines() == ["TOTAL 193.00", "Total: 5"]
    assert {r["durum"] for r in log} == {"düzeltildi"}


def test_sozlugu_olmayan_tur_dokunulmaz():
    assert K.correct_text("Totai", "form") == ("Totai", [])


@pytest.mark.xfail(reason="Bilinen hata: Malezya yer adı BUKIT, 'unit' kelimesine benzetiliyor (README: Hâlâ çözülemeyenler)",
                   strict=True)
def test_bilinen_hata_yer_adi():
    assert K.match_word("BUKIT", "invoice")["durum"] != "düzeltildi"
