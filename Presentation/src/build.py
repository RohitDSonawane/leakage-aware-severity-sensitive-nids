"""python build.py  ->  ../NIDS_From_Zero_to_Whole.html (one self-contained file)"""
import json
from pathlib import Path

import data

H = Path(__file__).parent
t = lambda n: (H / n).read_text(encoding="utf-8")
d = data.main()
d.pop("d5_keys")
gloss = json.loads(t("glossary.json"))
body = "\n".join(p.read_text(encoding="utf-8") for p in sorted(H.glob("ch*.html")))
rows = "".join(f"<tr><td><b>{k}</b></td><td>{v}</td></tr>" for k, v in gloss.items())
body = body.replace("{{GLOSSARY}}", rows)
js = t("app.js").replace("/* CHARTS */", t("charts.js"))
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>NIDS: from zero to whole</title><style>{t('style.css')}</style></head>
<body><div id="bar"><div class="where" id="where"></div><button id="contents">Contents</button><button id="present" class="hide">Present full screen</button></div>
<main>{body}</main>
<div id="nav"><button id="prev" aria-label="Previous slide">‹</button><div id="track"></div><span id="count"></span><button id="next" aria-label="Next slide">›</button></div>
<dialog id="toc"><header><h2>Contents</h2><button id="close">Close</button></header><div class="in"></div></dialog><div id="tip" role="tooltip"></div>
<script>const D={json.dumps(d, ensure_ascii=False)};const GLOSS={json.dumps(gloss, ensure_ascii=False)};
{js}</script></body></html>"""
out = H.parent / "NIDS_From_Zero_to_Whole.html"
out.write_text(page, encoding="utf-8")
print(out, round(len(page) / 1e3), "KB", body.count('<section class="s'), "slides")
