# İçerik çıkarımı · görülmemiş 20 belge (notebook 15, kurallar v3)

Kurallar değiştirilmeden, daha önce bakılmamış 20 test belgesinde ölçüldü. E-posta, CV ve makaleler OCR metninden, faturalar belge görüntüsünden elle değerlendirildi.

| Tür | d | y | k | b | Precision | Recall |
|---|---|---|---|---|---|---|
| email | 19 | 2 | 1 | 8 | 0.90 | 0.95 |
| invoice | 9 | 5 | 11 | 0 | 0.64 | 0.45 |
| resume | 9 | 2 | 5 | 14 | 0.82 | 0.64 |
| scientific_publication | 8 | 3 | 4 | 10 | 0.73 | 0.67 |
| **Toplam** | 45 | 12 | 21 | 32 | 0.79 | 0.68 |

Belge başına kararlar: `elle_kararlar.txt`.
