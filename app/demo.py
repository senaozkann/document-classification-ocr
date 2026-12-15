"""Final demosu: belge yükle → türünü söyle → içeriğini oku.

Çalıştırma (Colab): notebooks/17_demo.ipynb. Yerelde:
    python app/demo.py --model models/final_model_sroie.joblib --info models/final_model_sroie.json
"""
import argparse
import html
import json
import sys
import unicodedata
from pathlib import Path

import gradio as gr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import extract as X  # noqa: E402
from pipeline import analyze_file  # noqa: E402

TYPES = {  # tür → (Türkçe ad, renk, simge)
    "invoice": ("Fatura / Fiş", "#0f9d8a",
                '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2z"/><path d="M9 7h6M9 11h6M9 15h4"/>'),
    "email": ("E-posta", "#2f6fde", '<rect x="2" y="5" width="20" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>'),
    "resume": ("CV / Özgeçmiş", "#7c4ddb",
               '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>'),
    "scientific_publication": ("Bilimsel Makale", "#d9822b",
                               '<path d="M4 4h10l6 6v10H4z"/><path d="M14 4v6h6M8 14h8M8 17h6"/>'),
}
FIELD_NAMES = {
    "fatura_no": "Fatura No", "firma": "Firma", "toplam_tutar": "Toplam Tutar", "tutarlar": "Tutarlar",
    "tarih": "Tarih", "gonderen": "Gönderen", "alici": "Alıcı", "konu": "Konu", "e_postalar": "E-posta Adresleri",
    "govde_ozeti": "Mesajın Başı", "ad_soyad": "Ad Soyad", "universite": "Üniversite", "bolum_derece": "Bölüm / Derece",
    "e_posta": "E-posta", "telefon": "Telefon", "beceriler": "Beceriler", "baslik": "Başlık", "yazarlar": "Yazarlar",
    "ozet": "Özet (Abstract)", "anahtar_kelimeler": "Anahtar Kelimeler", "kaynakca_var": "Kaynakça",
}
MAIN_FIELD = {"invoice": "toplam_tutar", "email": "konu", "resume": "ad_soyad", "scientific_publication": "baslik"}


def _icon(paths, color, size=22):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{paths}</svg>')


def _val(v):
    if v in (None, "", [], {}):
        return None
    if isinstance(v, bool):
        return "Var" if v else "Yok"
    if isinstance(v, list):
        return ", ".join(map(str, v))
    if isinstance(v, dict):
        return " · ".join(f"{k}: {x}" for k, x in v.items())
    return str(v)


def result_card(r):
    if r.get("hata"):
        return f'<div class="card"><div class="warn">{html.escape(r["hata"])}</div></div>'
    label, probs = r["tur"], r["olasiliklar"]
    name, color, icon = TYPES.get(label, (X.TR_NAMES.get(label, label), "#555", ""))
    p = probs[label]
    ranked = sorted(probs.items(), key=lambda x: -x[1])

    if r["emin_degil"]:
        (l1, p1), (l2, p2) = ranked[:2]
        verdict = (f'<div class="unsure">Model emin değil — büyük ihtimalle <b>{TYPES.get(l1, (l1,))[0]}</b> '
                   f'(%{100 * p1:.0f}) ya da <b>{TYPES.get(l2, (l2,))[0]}</b> (%{100 * p2:.0f}). '
                   f'İçerik en olası türe göre okundu.</div>')
    else:
        verdict = ""

    bars = "".join(
        f'<div class="bar-row"><span class="bar-name">{TYPES.get(c, (c,))[0]}</span>'
        f'<span class="bar"><i style="width:{100 * q:.1f}%;background:{TYPES.get(c, ("", "#888"))[1]}"></i></span>'
        f'<span class="bar-val">%{f"{100 * q:.1f}".replace(".", ",")}</span></div>' for c, q in ranked)

    main = MAIN_FIELD.get(label)
    rows = []
    order = sorted(r["alanlar"], key=lambda k: k != main)          # ana alan en üstte, tam genişlikte
    for k, v in ((k, r["alanlar"][k]) for k in order):
        s = _val(v)
        cls = "field main" if k == main and s else "field"
        shown = html.escape(s[:300]) if s else '<span class="nf">belgede bulunamadı</span>'
        rows.append(f'<div class="{cls}"><div class="fk">{FIELD_NAMES.get(k, k)}</div><div class="fv">{shown}</div></div>')
    found = sum(_val(v) is not None for v in r["alanlar"].values())

    meta = [r["kaynak"], f'{r["sayfa"]} sayfa' + (f' (toplam {r["toplam_sayfa"]})' if r["toplam_sayfa"] > r["sayfa"] else "")]
    if r.get("ocr_guveni") is not None:
        meta.append(f'OCR güveni {r["ocr_guveni"]:.0f}/100')
    if r.get("donme"):
        meta.append(f'sayfa {r["donme"]:.0f}° döndürülerek okundu')
    if r.get("tablo", {}).get("has_table"):
        meta.append("tablo algılandı")

    return f"""
<div class="card">
  <div class="hero" style="--c:{color}">
    <div class="hero-icon">{_icon(icon, color, 30)}</div>
    <div class="hero-text"><div class="eyebrow">Belge türü</div><div class="type">{name}</div></div>
    <div class="conf"><div class="conf-num">%{100 * p:.0f}</div><div class="conf-lab">güven</div></div>
  </div>
  {verdict}
  <div class="section-title">Olasılıklar</div>
  <div class="bars">{bars}</div>
  <div class="section-title">Okunan içerik <span class="count">{found}/{len(r["alanlar"])} alan</span></div>
  <div class="fields">{''.join(rows)}</div>
  <div class="meta">{' · '.join(meta)}</div>
</div>"""


def steps_html(r):
    total = sum(s["sure_ms"] for s in r["adimlar"])
    items = "".join(
        f'<li><span class="dot"></span><div><b>{html.escape(s["adim"])}</b>'
        f'<span class="ms">{s["sure_ms"] / 1000:.2f} sn</span><div class="sd">{html.escape(s["detay"])}</div></div></li>'
        for s in r["adimlar"])
    return f'<div class="card"><ol class="steps">{items}</ol><div class="meta">Toplam {total / 1000:.1f} sn</div></div>'


def fixes_html(r):
    if not r["duzeltmeler"]:
        return ('<div class="card"><div class="meta">Bu belgede sözlükle düzeltilen kelime yok. '
                'OCR anahtar kelimeleri doğru okumuş ya da belgede geçmiyor.</div></div>')
    rows = "".join(f"<tr><td><code>{html.escape(a)}</code></td><td>→</td><td><b>{html.escape(b)}</b></td>"
                   f"<td>%{100 * s:.0f}</td></tr>" for a, b, s in r["duzeltmeler"])
    return ('<div class="card"><div class="meta" style="margin:0 0 8px">OCR\'ın yanlış okuduğu anahtar kelimeler, '
            'türün sözlüğündeki en benzer kelimeyle düzeltildi (Levenshtein benzerliği).</div>'
            f'<table class="fix"><tr><th>OCR</th><th></th><th>Sözlük</th><th>Benzerlik</th></tr>{rows}</table></div>')


EMPTY = """<div class="card empty"><div class="empty-icon">⇪</div>
<div>Soldan bir belge yükleyin ya da örneklerden birini seçin,<br>sonra <b>Belgeyi Oku</b>'ya basın.</div></div>"""

CSS = """
.gradio-container {max-width: 1240px !important; margin: auto; overflow-x: hidden}
#hdr {padding: 26px 30px; border-radius: 18px; color: #fff;
      background: radial-gradient(120% 140% at 0% 0%, #23407a 0%, #142850 45%, #0b1730 100%);}
#hdr .kicker {font-size: 12px; letter-spacing: .14em; text-transform: uppercase; opacity: .7}
#hdr, #hdr * {color: #fff !important}
#hdr h1 {font-size: 30px; margin: 6px 0 4px; font-weight: 700}
#hdr p {margin: 0; opacity: .85; font-size: 15px}
#hdr .chips {display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px}
#hdr .chip {display: flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 999px;
            background: rgba(255,255,255,.09); border: 1px solid rgba(255,255,255,.16); font-size: 13px}
#hdr .chip i {width: 8px; height: 8px; border-radius: 50%}
#read-btn {font-size: 16px; min-height: 48px; background: #0f9d8a; color: #fff; border: 0}
#read-btn:hover {background: #0b8475}
#doc img {object-fit: contain !important; max-height: 760px}
footer {display: none !important}
.cap {font-size: 13px; color: var(--body-text-color-subdued); margin-top: 6px}
.cap .lg {display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin: 0 4px 0 10px; vertical-align: -1px}
.card {border: 1px solid var(--border-color-primary); border-radius: 16px; padding: 20px;
       background: var(--block-background-fill)}
.card.empty {display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px;
             min-height: 360px; text-align: center; color: var(--body-text-color-subdued)}
.empty-icon {font-size: 34px; opacity: .5}
.hero {display: flex; align-items: center; gap: 16px; padding: 16px; border-radius: 14px;
       background: color-mix(in srgb, var(--c) 11%, transparent); border: 1px solid color-mix(in srgb, var(--c) 35%, transparent)}
.hero-icon {width: 54px; height: 54px; border-radius: 14px; display: grid; place-items: center;
            background: color-mix(in srgb, var(--c) 16%, transparent)}
.hero-text {flex: 1}
.eyebrow {font-size: 12px; text-transform: uppercase; letter-spacing: .1em; color: var(--body-text-color-subdued)}
.type {font-size: 28px; font-weight: 700; color: var(--c); line-height: 1.15}
.conf {text-align: right}
.conf-num {font-size: 30px; font-weight: 700; color: var(--c); font-variant-numeric: tabular-nums}
.conf-lab {font-size: 12px; color: var(--body-text-color-subdued)}
.unsure {margin-top: 12px; padding: 10px 14px; border-radius: 10px; background: rgba(230,160,30,.13);
         border: 1px solid rgba(230,160,30,.45); font-size: 14px}
.warn {padding: 14px; border-radius: 10px; background: rgba(220,60,60,.1); border: 1px solid rgba(220,60,60,.4)}
.section-title {margin: 20px 0 10px; font-size: 13px; font-weight: 600; text-transform: uppercase; letter-spacing: .08em;
                color: var(--body-text-color-subdued); display: flex; justify-content: space-between}
.count {text-transform: none; letter-spacing: 0; font-weight: 500}
.bar-row {display: grid; grid-template-columns: 130px 1fr 58px; align-items: center; gap: 10px; margin: 7px 0; font-size: 14px}
.bar {height: 9px; border-radius: 9px; background: var(--background-fill-secondary); overflow: hidden}
.bar i {display: block; height: 100%; border-radius: 9px}
.bar-val {text-align: right; font-variant-numeric: tabular-nums; color: var(--body-text-color-subdued)}
.fields {display: grid; grid-template-columns: 1fr 1fr; gap: 10px}
.field {padding: 11px 13px; border-radius: 11px; background: var(--background-fill-secondary); min-width: 0}
.field.main {grid-column: 1 / -1; background: color-mix(in srgb, #0f9d8a 9%, var(--background-fill-secondary))}
.fk {font-size: 12px; color: var(--body-text-color-subdued); margin-bottom: 3px}
.fv {font-size: 15px; font-weight: 600; overflow-wrap: anywhere}
.field.main .fv {font-size: 19px}
.nf {font-weight: 400; font-style: italic; color: var(--body-text-color-subdued)}
.meta {margin-top: 16px; font-size: 13px; color: var(--body-text-color-subdued)}
.steps {list-style: none; padding: 0; margin: 0}
.steps li {display: flex; gap: 12px; padding: 8px 0; border-bottom: 1px dashed var(--border-color-primary)}
.steps li:last-child {border-bottom: 0}
.steps .dot {width: 10px; height: 10px; margin-top: 6px; border-radius: 50%; background: #0f9d8a; flex: none}
.steps li > div {flex: 1}
.steps .ms {float: right; font-variant-numeric: tabular-nums; color: var(--body-text-color-subdued)}
.steps .sd {font-size: 13px; color: var(--body-text-color-subdued)}
table.fix {width: 100%; border-collapse: collapse; font-size: 14px}
table.fix td, table.fix th {padding: 6px 8px; border-bottom: 1px solid var(--border-color-primary); text-align: left}
#ftr {text-align: center; font-size: 13px; color: var(--body-text-color-subdued); padding: 8px 0 4px}
@media (max-width: 700px) {.fields {grid-template-columns: 1fr} .bar-row {grid-template-columns: 100px 1fr 50px}
                           #hdr h1 {font-size: 23px}}
"""


def header(classes):
    chips = "".join(f'<span class="chip"><i style="background:{TYPES[c][1]}"></i>{TYPES[c][0]}</span>'
                    for c in classes if c in TYPES)
    return f"""<div id="hdr">
<div class="kicker">KTÜN · Bilgisayar Mühendisliği · Bitirme Projesi</div>
<h1>OCR ile Belge Sınıflandırma ve İçerik Çıkarma</h1>
<p>Taranmış bir belge ya da PDF yükleyin: sistem belgenin türünü bulsun, içindeki bilgileri okusun.</p>
<div class="chips">{chips}</div></div>"""


def build(model, info, examples=()):
    thr = info.get("emin_degilim_esigi", 0.5)

    def run(file, progress=gr.Progress()):
        if file is None:
            raise gr.Error("Önce bir belge yükleyin.")
        path = file if isinstance(file, str) else getattr(file, "name", file)
        try:
            r = analyze_file(path, model, thr, progress)
        except Exception as e:  # arayüzde anlaşılır hata
            raise gr.Error(f"Belge işlenemedi: {e}")
        return r["onizleme"], result_card(r), steps_html(r), fixes_html(r), r["metin"]

    acc = info.get("test_accuracy")
    footer = (f'<div id="ftr">Sena Sultan Özkan · Danışman: Doç. Dr. Nurdan Baykan · '
              f'Tesseract OCR + karakter TF-IDF ve tablo özellikli Linear SVM'
              + (f' · RVL-CDIP test doğruluğu %{100 * acc:.2f}'.replace(".", ",") if acc else "") + '</div>')

    theme = gr.themes.Soft(primary_hue="teal", neutral_hue="slate",
                           font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"])
    kw = dict(theme=theme, css=CSS)
    new_api = int(gr.__version__.split(".")[0]) >= 6      # Gradio 6: tema ve CSS launch() içinde
    with gr.Blocks(title="Belge Sınıflandırma Demo", **({} if new_api else kw)) as app:
        gr.HTML(header(list(model.classes_)))
        with gr.Row(equal_height=False):
            with gr.Column(scale=5):
                f = gr.File(label="Belge (JPG, PNG veya PDF)", file_types=["image", ".pdf"], height=150)
                btn = gr.Button("Belgeyi Oku", variant="primary", elem_id="read-btn")
                if examples:
                    gr.Examples([[str(p)] for p, _ in examples], inputs=f, label="Örnek belgeler",
                                example_labels=[unicodedata.normalize("NFC", lab) for _, lab in examples], examples_per_page=8)
                gr.HTML('<div class="cap"><b>Okunan sayfa</b> · OCR kelime kutuları '
                        '<span class="lg" style="background:#22a06b"></span>güvenli '
                        '<span class="lg" style="background:#e68c1e"></span>düşük güven</div>')
                img = gr.Image(show_label=False, interactive=False, elem_id="doc", **({"buttons": ["fullscreen"]} if new_api else {}))
            with gr.Column(scale=7):
                card = gr.HTML(EMPTY)
                with gr.Tabs():
                    with gr.Tab("İşlem adımları"):
                        steps = gr.HTML()
                    with gr.Tab("Sözlük düzeltmeleri"):
                        fixes = gr.HTML()
                    with gr.Tab("Okunan metin"):
                        text = gr.Textbox(lines=14, max_lines=30, show_label=False)
        gr.HTML(footer)
        btn.click(run, f, [img, card, steps, fixes, text])
    return app, (kw if new_api else {})


if __name__ == "__main__":
    import joblib
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--info", required=True)
    ap.add_argument("--share", action="store_true")
    a = ap.parse_args()
    app, launch_kw = build(joblib.load(a.model), json.loads(Path(a.info).read_text()))
    app.launch(share=a.share, **launch_kw)
