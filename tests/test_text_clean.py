from text_clean import clean_text, normalize_for_model


def test_bos_ve_metin_olmayan_girdi():
    assert clean_text("") == ""
    assert clean_text(None) == ""


def test_sembol_satirlari_atilir():
    out = clean_text("|||  ~~ \nInvoice No: 123\n__ ..")
    assert out == "Invoice No: 123"


def test_satir_sonu_tirelemesi_birlesir():
    assert clean_text("To-\ntal: $15.00") == "Total: $15.00"


def test_tutar_ve_eposta_korunur():
    out = clean_text("Contact john@acme.com · Total $1,250.00")
    assert "john@acme.com" in out and "$1,250.00" in out


def test_model_icin_ortak_simgeler():
    out = normalize_for_model("Contact john@acme.com Total $1,250.00 on 12 May")
    assert out == "contact emailaddr total moneyamt on 0 may"
