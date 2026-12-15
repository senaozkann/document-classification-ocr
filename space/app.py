"""Hugging Face Spaces girişi: modeli ve örnekleri Space klasöründen yükleyip demo arayüzünü açar.

Space'e yükleme: notebooks/18_hf_space.ipynb (src/, app/, model/ ve örnekleri bu dosyanın yanına koyar).
"""
import json
import sys
from pathlib import Path

import joblib

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "src"), str(HERE / "app")]
import demo  # noqa: E402

MODEL = joblib.load(HERE / "model" / "final_model_sroie.joblib")
INFO = json.loads((HERE / "model" / "final_model_sroie.json").read_text())
EXAMPLES = [(p, p.stem) for p in sorted((HERE / "examples").glob("*"))
            if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".pdf"}]

app, launch_kw = demo.build(MODEL, INFO, EXAMPLES)
app.queue(default_concurrency_limit=2).launch(**launch_kw)
