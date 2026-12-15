import extract as X

FIS = """OJC MARKETING SDN BHD
(538358-H)
NO 2 JALAN BAYU
TAX INVOICE
Invoice No: PEGIV-1030765
Date: 15/01/2019
Qty Item Amt
Sub-Total 182.08
Total GST 10.92
Total Rounded 193.00
Cash 200.00
Change 7.00"""

EPOSTA = """From: Fernandez, Henry L.
To: Garcia, Rafael
Subject: RE: Meeting
Date: Thursday, November 30, 2000 10:39 AM
Rafael, please add these names."""


def test_fis_alanlari():
    f = X.extract_invoice(FIS)
    assert f["firma"] == "OJC MARKETING SDN BHD"          # kayıt numarası "(538358-H)" alınmaz
    assert f["fatura_no"] == "PEGIV-1030765"
    assert f["tarih"] == "15/01/2019"
    assert f["toplam_tutar"] == "193.00"                  # Sub-Total, GST, Cash, Change değil


def test_sozluk_duzeltmesiyle_toplam_bulunur():
    res = X.extract(FIS.replace("Total Rounded", "Totai Rounded"), "invoice")
    assert res["alanlar"]["toplam_tutar"] == "193.00"
    assert ("Totai", "total", 0.8) in res["sozluk_duzeltmeleri"]


def test_eposta_basliklari():
    f = X.extract_email(EPOSTA)
    assert f["gonderen"] == "Fernandez, Henry L."
    assert f["alici"] == "Garcia, Rafael"
    assert f["konu"] == "RE: Meeting"
    assert f["govde_ozeti"].startswith("Rafael")


def test_tarih_gecersiz_sayilari_atlar():
    # "70.00.00" tarih değil (gün/ay aralığı dışında)
    assert X.find_date("Ref 70.00.00 dated 04/01/2018") == "04/01/2018"


def test_telefon_belge_numarasini_almaz():
    assert X.find_phone("Tel: (617) 555-1234") == "(617) 555-1234"
    assert X.find_phone("Document No 50145702") is None


def test_bulunamayan_alan_gosterimi():
    shown = X.show({"firma": None, "tarih": "1/31/94"})
    assert shown == {"firma": X.NOT_FOUND, "tarih": "1/31/94"}


def test_ozet_cumlesi():
    assert X.summarize("invoice", {"fatura_no": "25443", "firma": "ACME INC"}).startswith("Bu bir fatura: Fatura no 25443")
    assert "okunamadı" in X.summarize("invoice", {})
