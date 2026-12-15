"""Belge → tür + içerik: demo arayüzünün kullandığı uçtan uca akış.

    dosya (JPG/PNG/PDF) ─► görüntü ─► OCR (yön düzeltme, x2 büyütme) ─► metin temizleme
        ─► sınıflandırma (karakter TF-IDF + tablo özellikleri, kalibre Linear SVM; "emin değilim" eşiği)
        ─► anahtar kelime sözlüğü (Levenshtein) ─► türe özel içerik çıkarma

Dijital PDF'te (metin katmanı varsa) OCR yapılmaz, metin doğrudan PDF'ten okunur.
Her adımın süresi ölçülür; OCR kelime kutuları görüntünün üzerine çizilir.
"""
import time

import cv2
import numpy as np

import extract as X
from final_model import TAB_COLS, UNSURE
from ocr_core import detect_table, join_label_lines, ocr_with_orientation
from text_clean import clean_text, normalize_for_model

MAX_PAGES = 3            # çok sayfalı PDF'te okunacak en fazla sayfa
MIN_LAYER_WORDS = 20     # PDF metin katmanında en az bu kadar kelime varsa dijital PDF sayılır
MIN_WORDS = 5            # bundan az kelime okunursa sınıflandırma yapılmaz


def _dark(img):
    # renkli yazı gri tonda soluk kalmasın: her pikselin en koyu kanalı
    return img.min(axis=2) if img.ndim == 3 else img


def load_pages(path, max_pages=MAX_PAGES):
    """Resim → [gri görüntü]; PDF → ilk sayfaların görüntüleri, metin katmanı, toplam sayfa."""
    path = str(path)
    if path.lower().endswith(".pdf"):
        import pymupdf
        with pymupdf.open(path) as doc:
            n = len(doc)
            pages, layer = [], []
            for i in range(min(n, max_pages)):
                pix = doc[i].get_pixmap(dpi=200, colorspace=pymupdf.csRGB)
                arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.stride)
                pages.append(_dark(arr[:, :pix.width * 3].reshape(pix.height, pix.width, 3).copy()))
                layer.append(doc[i].get_text("text"))
        return pages, layer, n
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Dosya okunamadı. JPG, PNG ya da PDF yükleyin.")
    return [_dark(img)], [], 1


def draw_boxes(gray, ocr, max_side=1400):
    """OCR kelime kutuları: güvenli okunan kelime yeşil, düşük güvenli (< 60) turuncu."""
    rgb = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    h, w = gray.shape
    over = rgb.copy()
    for (x0, y0, x1, y1), c in zip(ocr.get("boxes", []), ocr.get("confs", [])):
        p0 = (int(x0 * w / 1000), int(y0 * h / 1000))
        p1 = (int(x1 * w / 1000), int(y1 * h / 1000))
        col = (34, 160, 107) if c >= 60 else (230, 140, 30)
        cv2.rectangle(over, p0, p1, col, -1)
        cv2.rectangle(rgb, p0, p1, col, max(1, w // 900), cv2.LINE_AA)
    rgb = cv2.addWeighted(over, 0.18, rgb, 0.82, 0)
    s = max_side / max(h, w)
    return cv2.resize(rgb, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else rgb


class _Timer:
    def __init__(self, progress=None):
        self.steps, self.progress, self._t = [], progress, None

    def start(self, frac, name):
        if self.progress is not None:
            self.progress(frac, desc=name)
        self._t, self._name = time.perf_counter(), name

    def stop(self, detail=""):
        self.steps.append({"adim": self._name, "sure_ms": round(1000 * (time.perf_counter() - self._t)),
                           "detay": detail})


def analyze_file(path, model, threshold, progress=None):
    """Tek dosyayı uçtan uca işler. `progress(oran, desc=...)` verilirse adım adım ilerleme bildirir."""
    T = _Timer(progress)

    T.start(0.05, "Belge yükleniyor")
    pages, layer, n_pages = load_pages(path)
    T.stop(f"{n_pages} sayfa" if n_pages > 1 else f"{pages[0].shape[1]}×{pages[0].shape[0]} piksel")

    digital = len(" ".join(layer).split()) >= MIN_LAYER_WORDS
    rotated, conf, preview = 0, None, None
    if digital:
        T.start(0.25, "PDF metin katmanı okunuyor")
        raw = "\n".join(layer)
        preview = cv2.cvtColor(pages[0], cv2.COLOR_GRAY2RGB)
        T.stop("dijital PDF, OCR gerekmedi")
        source = "PDF metin katmanı"
    else:
        raws, confs = [], []
        for i, img in enumerate(pages):
            T.start(0.15 + 0.45 * i / len(pages), f"OCR (Tesseract) · sayfa {i + 1}/{len(pages)}")
            g, o, ang = ocr_with_orientation(img)
            raws.append(join_label_lines(o)); confs.append(o["mean_conf"])
            if i == 0:
                rotated, preview = ang, draw_boxes(g, o)
            T.stop(f"{o['n_words']} kelime · ort. güven {o['mean_conf']:.0f}" + (f" · {ang:.0f}° döndürüldü" if ang else ""))
        raw, conf, source = "\n".join(raws), round(float(np.mean(confs)), 1), "OCR"

    T.start(0.65, "Metin temizleniyor")
    clean = clean_text(raw)
    first_clean = clean_text(layer[0]) if digital else clean_text(raws[0])
    T.stop(f"{len(clean.split())} kelime kaldı")

    res = {"kaynak": source, "sayfa": len(pages), "toplam_sayfa": n_pages, "donme": rotated,
           "ocr_guveni": conf, "metin": clean, "onizleme": preview, "tur": None, "emin_degil": False,
           "olasiliklar": {}, "alanlar": {}, "duzeltmeler": [], "adimlar": T.steps}
    if len(first_clean.split()) < MIN_WORDS:
        res["hata"] = "Belgeden yeterli metin okunamadı (5 kelimeden az)."
        return res

    T.start(0.75, "Belge türü tahmin ediliyor")
    table = detect_table(pages[0])
    labels, P = model.decide([normalize_for_model(first_clean)], [table], threshold)
    probs = {c: float(p) for c, p in zip(model.classes_, P[0])}
    best = max(probs, key=probs.get)
    T.stop(f"{X.TR_NAMES.get(best, best)} %{100 * probs[best]:.0f}" + (" · tablo var" if table["has_table"] else ""))

    T.start(0.88, "İçerik çıkarılıyor")
    ext = X.extract(clean, best, keyword_fix=True)
    T.stop(f"{sum(v not in (None, '', [], {}) for v in ext['alanlar'].values())}/{len(ext['alanlar'])} alan bulundu")
    if progress is not None:
        progress(1.0, desc="Bitti")

    res.update(tur=best, emin_degil=labels[0] == UNSURE, olasiliklar=probs, tablo=table,
               alanlar=ext["alanlar"], ozet=ext["ozet"], duzeltmeler=ext["sozluk_duzeltmeleri"])
    return res
