#!/usr/bin/env python3
"""Download CRA T3010 open-data CSVs (List of charities) for recent years into funders/raw/<year>/.
Source: open.canada.ca, Open Government Licence - Canada."""
import json, os, sys, urllib.request

DATASETS = {  # year -> CKAN package id
    "2025": "4b60228a-2b78-45d3-8e05-f7150b8fe8d8",
    "2024": "80c00cdb-1358-415c-bb8b-0de7f12675b8",
    "2023": "05b3abd0-e70f-4b3b-a9c5-acc436bd15b6",
}
WANT = ["ident", "qualified_donees", "financial_section_a_b_and_c", "new_ongoing_programs", "directors", "financial_d_and_schedule_6"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (compatible; funders-data/1.0)"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300)


def main():
    years = sys.argv[1:] or list(DATASETS)
    for y in years:
        pkg = json.load(get(f"https://open.canada.ca/data/api/3/action/package_show?id={DATASETS[y]}"))["result"]
        out = os.path.join(ROOT, "raw", y)
        os.makedirs(out, exist_ok=True)
        for r in pkg["resources"]:
            name = r["url"].split("/")[-1]
            if name == "codes_en.pdf" and y == years[0]:
                url = r["url"] if r["url"].startswith("http") else "https://open.canada.ca" + r["url"]
                with get(url) as resp, open(os.path.join(ROOT, "raw", "codes_en.pdf"), "wb") as f:
                    f.write(resp.read())
            if r.get("format") != "CSV" or not any(name.startswith(w + "_") for w in WANT):
                continue
            key = next(w for w in WANT if name.startswith(w + "_"))
            if key == "financial_section_a_b_and_c" and name.startswith("financial_d"):
                continue
            dest = os.path.join(out, key + ".csv")
            url = r["url"] if r["url"].startswith("http") else "https://open.canada.ca" + r["url"]
            with get(url) as resp, open(dest, "wb") as f:
                while True:
                    b = resp.read(1 << 20)
                    if not b:
                        break
                    f.write(b)
            print(y, key, os.path.getsize(dest))


if __name__ == "__main__":
    main()
