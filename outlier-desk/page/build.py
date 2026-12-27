"""Copies each desk's results into page/data/, keeping only what the page shows. python outlier-desk/page/build.py"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
KEEP = ("platform", "account", "url", "text", "opening", "transcript", "views", "base", "x", "hours", "seconds", "running")
(HERE / "data").mkdir(exist_ok=True)
for path in sorted((HERE.parent / "out").glob("*.json")):
    d = json.loads(path.read_text())
    videos = []
    for v in d["videos"]:
        small = {k: v[k] for k in KEEP if v.get(k) not in (None, "", False)} | {"text": v["text"]}
        if v["x"] < 2:              # ordinary videos are only dots on the chart
            small = {k: v[k] for k in ("platform", "account", "url", "x")} | {"text": ""}
        videos.append(small)
    out = {k: d[k] for k in ("desk", "name", "who", "language", "claims", "generated_utc", "problems", "accounts", "lessons", "backtest")} | {"videos": videos}
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    (HERE / "data" / path.name).write_text(text)
    print(path.stem, len(videos), "videos", len(text) // 1000, "KB")
