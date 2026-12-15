"""src/ klasörünü import yoluna ekler. Testler kısa metin parçalarıyla çalışır: veri seti, Tesseract ya da model gerekmez.
Girdiler projede gözlenen gerçek OCR durumlarından alındı (ör. "Totai", "Amty", "70.00.00", SROIE fiş düzeni)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
