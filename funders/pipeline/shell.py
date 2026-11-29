"""HTML shell shared by the site builder and the report generator."""
import html as _h, json

E = _h.escape
CSS = """
:root{--bg:#f7f8f6;--card:#fff;--ink:#17201b;--muted:#5b6660;--line:#e3e7e4;--brand:#0f6b4f;--brand2:#e9f4ef;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--bg:#0f1412;--card:#161d1a;--ink:#e8eeea;--muted:#9aa7a0;--line:#26302b;--brand:#4cc79a;--brand2:#18302a;--warn:#e0b45c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--brand)}header,main,footer{max-width:980px;margin:0 auto;padding:0 16px}
header{display:flex;justify-content:space-between;align-items:center;padding-top:18px;padding-bottom:6px}
.logo{font-weight:700;text-decoration:none;color:var(--ink);font-size:18px}.logo span{color:var(--brand)}
nav a{margin-left:14px;font-size:15px;text-decoration:none}
h1{font-size:clamp(28px,5vw,42px);line-height:1.15;margin:28px 0 10px}h2{font-size:24px;margin:34px 0 10px}h3{margin:20px 0 6px}
.lead{font-size:19px;color:var(--muted);max-width:720px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;margin:16px 0}
.btn{display:inline-block;background:var(--brand);color:#fff;padding:12px 20px;border-radius:10px;text-decoration:none;font-weight:600;border:0;cursor:pointer;font-size:16px}
@media (prefers-color-scheme:dark){.btn{color:#06150f}}
.btn.alt{background:transparent;color:var(--brand);border:1px solid var(--brand)}
input,select{font:inherit;padding:11px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);width:100%}
.row{display:flex;gap:10px;flex-wrap:wrap}.row>*{flex:1 1 200px}
table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;padding:8px 6px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:13px;text-transform:uppercase;letter-spacing:.03em;color:var(--muted)}td.n,th.n{text-align:right;white-space:nowrap}
.tablewrap{overflow-x:auto}.muted{color:var(--muted)}.small{font-size:14px}.pill{display:inline-block;background:var(--brand2);color:var(--brand);border-radius:99px;padding:2px 10px;font-size:13px;margin:2px 4px 2px 0}
.grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}
.stat{font-size:26px;font-weight:700}.blur{filter:blur(5px);user-select:none}
.price{font-size:34px;font-weight:800}.list li{margin:6px 0}
footer{color:var(--muted);font-size:13px;padding-top:30px;padding-bottom:40px}
#results .item{padding:10px 0;border-bottom:1px solid var(--line);cursor:pointer}#results .item:hover{color:var(--brand)}
"""


def page(title, desc, body, path="", extra_head="", schema=None):
    canon = f"https://bilalhussain.dev/funders/{path}"
    sch = f'<script type="application/ld+json">{json.dumps(schema)}</script>' if schema else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{canon}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{canon}">
<link rel="stylesheet" href="/funders/s.css?v=1">{extra_head}{sch}</head><body>
<header><a class="logo" href="/funders/">Funder<span>Finder</span> Canada</a><nav><a href="/funders/#lookup">Free lookup</a><a href="/funders/causes/">By cause</a><a href="/funders/#report">Report</a></nav></header>
<main>{body}</main>
<footer><p>Grant data comes from charities' own T3010 returns, published by the Canada Revenue Agency as open data. Contains information licensed under the
<a href="https://open.canada.ca/en/open-government-licence-canada">Open Government Licence – Canada</a>. Figures are what each charity reported; the newest year may be incomplete while the CRA processes returns.
Not affiliated with the CRA. Questions: <a href="mailto:collaboration@bilalhussain.dev">collaboration@bilalhussain.dev</a>. Built in Toronto by Bilal Hussain.</p></footer>
</body></html>"""
