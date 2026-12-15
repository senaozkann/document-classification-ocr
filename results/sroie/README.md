# SROIE fiş veri seti sonuçları (notebook 16, 15 Aralık 2026)

SROIE (ICDAR 2019): 626 eğitim, 347 test fişi; her fişte doğru firma, tarih, adres, toplam.

## Mevcut model fişleri ne sanıyor? (347 test fişi, eğitimde fiş yok)

| Tahmin | Sayı | Oran |
|---|---|---|
| invoice | 313 | %90,2 |
| email | 33 | %9,5 |
| emin değilim | 1 | %0,3 |

## İçerik çıkarma (mevcut fatura kuralları, 347 test fişi)

| Alan | Doğru | Boş |
|---|---|---|
| Firma (benzerlik ≥ 0,8) | %21,6 | %4,3 |
| Tarih (gün/ay/yıl) | %60,8 | %20,2 |
| Toplam (sayısal eşitlik) | %44,1 | %12,7 |

## Fiş eğitim verisiyle yeniden eğitim (+620 fiş → invoice)

| | Eski | Yeni |
|---|---|---|
| RVL-CDIP test doğruluğu (400) | %94,00 | %94,25 |
| RVL-CDIP macro-F1 | 0,940 | 0,943 |
| SROIE testte invoice oranı (347) | %90,5 | %99,7 |
