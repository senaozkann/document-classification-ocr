"""Türe özel anahtar kelime sözlüğü + Levenshtein kelime benzerliği (Nurdan Baykan, 26 Kasım görüşmesi).

Akış (her OCR kelimesi için):
  1. Kelime, belgenin türüne ait sözlükte birebir var mı?  → varsa olduğu gibi kalır ("tam eşleşme").
  2. Ana sözlükte (genel İngilizce sözlük, ~82 bin kelime) var mı? → gerçek bir kelimedir, olduğu gibi kalır
     ("ana sözlükte var"). Bu adım olmadan 10 kelimelik tür sözlüğü gerçek kelimeleri de bozuyordu:
     faturada "department" → "payment", CV'de "development" → "department", e-postada "data" → "date".
  3. Yoksa sözlükteki 10 kelimenin her biriyle harf harf karşılaştırılır:
        benzerlik = 1 - Levenshtein(kelime, sözlük kelimesi) / max(iki kelimenin uzunluğu)
  4. Benzerlikler büyükten küçüğe sıralanır, en yüksek olan seçilir.
  Karşılaştırma sadece anahtar kelimelerin geçebileceği yerlerde yapılır (satır başı, ":" öncesi, kısa başlık satırı).
  5. En yüksek benzerlik %50'nin üstündeyse OCR kelimesinin yerine sözlük kelimesi konur ("düzeltildi":
     universe → university). Hiçbiri %50'yi geçmezse kelime 11. sınıf "unknown" olur ve metin değişmez.

Sadece İngilizce. Bu adım SymSpell'den farklıdır: SymSpell bütün İngilizce sözlüğe bakar, burada belgenin
türünü tanımlayan küçük sözlüğe bakılır ve her aday için benzerlik oranı açıkça verilir.
"""
import re

UNKNOWN = "unknown"
THRESHOLD = 0.50          # en yüksek benzerlik bunun ÜSTÜNDE olmalı
SHORT_LEN, SHORT_THRESHOLD = 4, 0.75   # ≤ 4 harfli kelimede 1 harf fark %75 eder; "pre" → "price", "toma" → "total" olmasın

# Her tür için 10 anahtar kelime (e-postada "bcc" eklendi: ölçümde 13 kez "cc" sanılıyordu; son sınıf: unknown). Çıkarılan alanların etiketleri + türü tanımlayan başlıklar.
KEYWORDS = {
    "email": ["from", "to", "cc", "bcc", "subject", "date", "sent", "message", "original", "attachment", "forwarded"],
    "invoice": ["invoice", "number", "date", "company", "quantity", "unit", "price", "amount", "total", "payment",
                # fişlerde (SROIE) tam kelime yerine kısaltma geçiyor: Qty, Inv No, Amt; ve vergi satırı
                "qty", "inv", "amt", "tax"],
    "resume": ["name", "university", "college", "department", "degree", "education", "experience", "skills",
               "publications", "references"],
    "scientific_publication": ["abstract", "keywords", "introduction", "materials", "methods", "results",
                               "discussion", "conclusion", "references", "contents"],
}

MIN_LEN = 3               # 1-2 harfli parçalar ("a", "of", OCR kırıntısı) karşılaştırılmaz
# OCR boşluğu kaçırınca kelimeler birleşir ("MessageFrom"); küçük → büyük harf geçişinden ayrı kelime sayılır
_TOKEN = re.compile(r"[A-Z0-9]*[a-z0-9]+(?=[A-Z][a-z])|[A-Za-z0-9]+")


def levenshtein(a, b):
    """İki kelime arasındaki en az harf işlemi (ekleme, silme, değiştirme) sayısı."""
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def similarity(a, b):
    a, b = a.lower(), b.lower()
    return 1 - levenshtein(a, b) / max(len(a), len(b), 1)


_MAIN = None


def main_dict():
    """Ana sözlük: SymSpell'in İngilizce sıklık sözlüğü (symspellpy paketiyle gelir)."""
    global _MAIN
    if _MAIN is None:
        from importlib import resources
        path = resources.files("symspellpy") / "frequency_dictionary_en_82_765.txt"
        _MAIN = {l.split()[0] for l in path.read_text().splitlines() if l.strip()}
    return _MAIN


def match_word(word, label, use_main=True):
    """Tek kelime → {"kelime", "sonuc", "durum", "adaylar"}.
    durum: "tam eşleşme" | "ana sözlükte var" | "düzeltildi" | "unknown";
    adaylar: (sözlük kelimesi, benzerlik) büyükten küçüğe."""
    words = KEYWORDS[label]
    w = word.lower()
    if w in words:
        return {"kelime": word, "sonuc": w, "durum": "tam eşleşme", "adaylar": [(w, 1.0)]}
    if use_main and w in main_dict():
        return {"kelime": word, "sonuc": word, "durum": "ana sözlükte var", "adaylar": []}
    ranked = sorted(((k, similarity(w, k)) for k in words), key=lambda x: -x[1])
    best, score = ranked[0]
    need = SHORT_THRESHOLD if len(w) <= SHORT_LEN else THRESHOLD
    if score > need or (need == SHORT_THRESHOLD and score >= need):
        return {"kelime": word, "sonuc": best, "durum": "düzeltildi", "adaylar": ranked}
    return {"kelime": word, "sonuc": UNKNOWN, "durum": "unknown", "adaylar": ranked}


def _same_case(src, new):
    letters = [c for c in src if c.isalpha()]
    if sum(c.isupper() for c in letters) > len(letters) / 2:      # "EDUCATlON" → "EDUCATION"
        return new.upper()
    if src[:1].isupper():
        return new.capitalize()
    return new


def _candidate_spans(line):
    """Anahtar kelimelerin geçtiği yerler: büyük harfle başlayan satırın ilk kelimesi (paragraf devamı satırları
    küçük harfle başlar), ":" önündeki kelime ve kısa satırların
    (≤ 4 kelime: "ABSTRACT", "Education", "Invoice No.") bütün kelimeleri. Uzun metin satırlarındaki kelimeler
    karşılaştırılmaz; yoksa özetteki "convolutional" gibi teknik kelimeler "conclusion" oluyordu."""
    toks = list(_TOKEN.finditer(line))
    short = len(line.split()) <= 4
    for k, m in enumerate(toks):
        if short or (k == 0 and m.group(0)[:1].isupper()) or line[m.end():m.end() + 2].lstrip().startswith((":", ";")):
            yield m


def correct_text(text, label, use_main=True):
    """Metindeki aday kelimeleri sözlükle eşleştirir. Döner: (düzeltilmiş metin, kayıtlar listesi)."""
    if label not in KEYWORDS or not text:
        return text, []
    out_lines, log = [], []
    for ln, line in enumerate(text.splitlines()):
        pieces, last = [], 0
        for m in _candidate_spans(line):
            tok = m.group(0)
            if len(tok) < MIN_LEN or sum(c.isalpha() for c in tok) < 2:
                continue
            r = match_word(tok, label, use_main)
            r["satir"] = ln
            log.append(r)
            if r["durum"] == "düzeltildi":
                pieces += [line[last:m.start()], _same_case(tok, r["sonuc"])]
                last = m.end()
        pieces.append(line[last:])
        out_lines.append("".join(pieces))
    return "\n".join(out_lines), log


def summary(log):
    """Kayıtlardan sayım: tam eşleşme / düzeltildi / unknown."""
    out = {"tam eşleşme": 0, "ana sözlükte var": 0, "düzeltildi": 0, "unknown": 0}
    for r in log:
        out[r["durum"]] += 1
    return out
