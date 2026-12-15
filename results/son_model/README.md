# Son model: ablasyon, eşik ve karışıklık matrisi (notebook 19, 15 Aralık 2026)

Son model: karakter TF-IDF + 5 tablo özelliği + olasılık kalibrasyonlu Linear SVM. Eğitim: RVL-CDIP eğitim belgeleri (boş OCR hariç 1.569) + SROIE eğitim fişleri (626 fişten OCR'ı boş olmayan 620) = 2.189 belge. C = 0,5, tablo ağırlığı = 0,1, "emin değilim" eşiği = 0,45 (doğrulama setinde seçildi).

## Ablasyon (RVL-CDIP test, 400 belge; aynı eğitim verisi)

| Model | Doğruluk | Macro-F1 |
|---|---|---|
| Yalnız metin (karakter TF-IDF + Linear SVM) | %92,50 | 0,926 |
| + tablo özelliği | %93,25 | 0,933 |
| + olasılık kalibrasyonu (son model) | **%94,25** | **0,943** |

Kalibrasyon 5 katlı çapraz doğrulamayla 5 SVM'in olasılıklarını birleştirdiği için doğruluğu da artırıyor.

## "Emin değilim" eşiği

| Eşik | Doğrulama: kapsama | Doğrulama: karar verilende doğruluk | Test: kapsama | Test: karar verilende doğruluk | Test: emin değil | Test: kaçan hata |
|---|---|---|---|---|---|---|
| yok | %100 | %95,25 | %100 | %94,25 | 0 | 23 |
| **0,45** | %99,75 | %95,24 | %99,50 | %94,22 | 2 | 23 |
| 0,50 | %99,00 | %95,45 | %98,25 | %94,66 | 7 | 21 |
| 0,60 | %95,75 | %96,87 | %96,00 | %95,57 | 16 | 17 |
| 0,70 | %94,00 | %97,61 | %94,50 | %96,03 | 22 | 15 |

0,45 eşiği neredeyse hiç belgeyi reddetmiyor. Hataları yakalamak için daha yüksek bir eşik (ör. 0,60) gerekir; bu da belgelerin yaklaşık %4'ünü "emin değilim" yapar.

## Karışıklık matrisi (RVL-CDIP test; satır: gerçek, sütun: tahmin)

| | e-posta | fatura | CV | makale |
|---|---|---|---|---|
| **e-posta** | 93 | 3 | 0 | 4 |
| **fatura** | 1 | 98 | 1 | 0 |
| **CV** | 1 | 3 | 95 | 1 |
| **makale** | 2 | 6 | 1 | 91 |

23 hatanın 12'si "fatura" sütununda: kötü okunan belgeler fatura sanılıyor.

## SROIE test fişleri (347)

| Model | Eşikli (0,45) | Eşiksiz |
|---|---|---|
| Eski model (yalnız RVL-CDIP) | 313 fatura (%90,2), 33 e-posta, 1 emin değil | %90,5 fatura |
| Son model | 346 fatura (%99,7), 1 e-posta | %99,7 fatura |
