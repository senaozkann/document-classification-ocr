import numpy as np
import pytest

pipeline = pytest.importorskip("pipeline")   # cv2 ve pytesseract paketleri gerekir (Tesseract programı gerekmez)


def test_kutular_cizilir_ve_kucultulur():
    gray = np.full((2000, 1000), 255, np.uint8)
    ocr = {"boxes": [[100, 100, 300, 150], [100, 200, 300, 250]], "confs": [95, 30]}
    out = pipeline.draw_boxes(gray, ocr, max_side=1400)
    assert out.shape == (1400, 700, 3)
    assert out.mean() < 255                      # kutular çizildi


def test_okunamayan_dosya_anlasilir_hata(tmp_path):
    bad = tmp_path / "bozuk.png"
    bad.write_bytes(b"resim degil")
    with pytest.raises(ValueError, match="okunamadı"):
        pipeline.load_pages(bad)
