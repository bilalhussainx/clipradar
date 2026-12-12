#!/usr/bin/env python3
"""ClipRadar scraper: pulls live clipping campaigns from public Content Rewards pages.

Stdlib only. Writes data/campaigns.json (current snapshot) and appends to
data/history.jsonl so we can compute budget burn rate between runs.

Extraction order (most to least structured):
  1. Next.js payloads embedded in the HTML (__NEXT_DATA__ or self.__next_f.push chunks)
  2. Visible card text next to /c/campaigns/<uuid> links
Raw HTML is saved to debug/ so a failed parse can be fixed from the Actions artifact.
"""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
DEBUG = os.path.join(ROOT, "debug")
SOURCES = [
    ("contentrewards", "https://contentrewards.com/c/discover"),
    ("contentrewards", "https://contentrewards.com/c/discover/clipping"),
    ("contentrewards", "https://contentrewards.com/c/discover/ugc"),
]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"fetch {url} failed ({e}), try {i + 1}", file=sys.stderr)
            time.sleep(3 * (i + 1))
    return ""


# ---------- step 1: structured payloads ----------

def next_payload_text(html):
    """Concatenate every decoded Next.js flight chunk plus __NEXT_DATA__."""
    parts = []
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if m:
        parts.append(m.group(1))
    for chunk in re.findall(r'self\.__next_f\.push\(\[\d+,\s*("(?:[^"\\]|\\.)*")\]\)', html, re.S):
        try:
            parts.append(json.loads(chunk))
        except Exception:  # noqa: BLE001
            pass
    return "\n".join(parts)


def balanced_object(text, start):
    """Return the JSON object string that encloses index `start`."""
    depth, i = 0, start
    while i >= 0:  # walk back to the opening brace of the enclosing object
        c = text[i]
        if c == "}":
            depth += 1
        elif c == "{":
            if depth == 0:
                break
            depth -= 1
        i -= 1
    if i < 0:
        return None
    depth, j, in_str, esc = 0, i, False, False
    while j < len(text):
        c = text[j]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
        j += 1
    return None


def pick(d, *patterns, kind=(int, float, str)):
    """First value whose key matches the earliest pattern (patterns are in priority order)."""
    for p in patterns:
        for k, v in d.items():
            kl = k.lower()
            if "success" in kl and "success" not in p:
                continue
            if re.search(p, kl) and isinstance(v, kind) and not isinstance(v, bool):
                return v
    return None


def money(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "").strip()
    m = re.search(r"\$?\s*(\d+(?:\.\d+)?)\s*([kKmM]?)", s)
    if not m:
        return None
    n = float(m.group(1))
    return n * {"k": 1e3, "m": 1e6}.get(m.group(2).lower(), 1)


def from_payload(text):
    found = {}
    for m in re.finditer(r'"(?:id|campaignId|campaign_id)"\s*:\s*"(' + UUID + ')"', text):
        cid = m.group(1)
        raw = balanced_object(text, m.start())
        if not raw:
            continue
        try:
            d = json.loads(raw)
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(d, dict):
            continue
        if not found and os.environ.get("CLIPRADAR_DEBUG_KEYS", "0") == "1":
            print("sample campaign object:", json.dumps(d)[:3000], file=sys.stderr)
        if "budgetTotalRaw" in d:  # Content Rewards discover schema (seen Nov 28, 2026)
            launched = d.get("launchedAtMs")
            found[cid] = {
                "id": cid, "title": (d.get("title") or "").strip(), "brand": d.get("brand"),
                "type": d.get("type"), "category": d.get("category"),
                "rate_per_1k": d.get("payoutSortRaw") if d.get("payoutSortRaw") is not None else money(d.get("ratePer1kLabel")),
                "budget_total": d.get("budgetTotalRaw"), "budget_spent": d.get("budgetSpentRaw"),
                "budget_left": d.get("availableBudgetRaw"), "creators": d.get("creatorCountRaw"),
                "submissions": d.get("submissionCountRaw"),
                "max_payout": (d["maxPayoutCents"] / 100) if d.get("maxPayoutCents") else None,
                "platforms": d.get("platforms"), "requires_application": d.get("requiresApplication"),
                "verified": d.get("isVerified"),
                "launched_at": datetime.fromtimestamp(launched / 1000, timezone.utc).isoformat(timespec="seconds") if launched else None,
            }
            continue
        rate = pick(d, r"reward.*(1k|thousand|per)", r"cpm", r"rate")
        total = pick(d, r"total.*budget", r"^budget$", r"budget.*total")
        if rate is None and total is None:
            continue
        c = {
            "id": cid,
            "title": pick(d, r"^title$", r"^name$", kind=str),
            "brand": pick(d, r"brand", r"company.*name", r"creator.*name", kind=str),
            "type": pick(d, r"type", r"category", kind=str),
            "rate_per_1k": money(rate),
            "budget_total": money(total),
            "budget_spent": money(pick(d, r"spent", r"used")),
            "budget_left": money(pick(d, r"left", r"remaining")),
            "creators": pick(d, r"creators?_?(count)?$", r"participant", r"submitter", r"clipper", r"member", r"applicant", kind=(int, float)),
            "success_rate": pick(d, r"success", r"approv", kind=(int, float)),
            "platforms": pick(d, r"platform", kind=(list, str)),
            "funded_at": (pick(d, r"funded", r"created", r"started", kind=str) or "").split(":")[0] or None,
            "requires_application": next((v for k, v in d.items() if "applic" in k.lower() and isinstance(v, bool)), None),
        }
        prev = found.get(cid)
        if not prev or sum(v is not None for v in c.values()) > sum(v is not None for v in prev.values()):
            found[cid] = c
    return found


# ---------- step 2: visible card text ----------

def strip_tags(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "\n", s)
    s = re.sub(r"&amp;", "&", s)
    return re.sub(r"\n\s*\n+", "\n", s)


def from_cards(html):
    found = {}
    for m in re.finditer(r'href="(?:https://contentrewards\.com)?/c/campaigns/(' + UUID + r')[^"]*"', html):
        cid = m.group(1)
        end = html.find("</a>", m.end())
        block = strip_tags(html[m.end():end if end > 0 else m.end() + 4000])
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        text = " | ".join(lines)
        rate = re.search(r"\$([\d.,]+[kK]?)\s*/\s*1[kK]", text)
        budget = re.search(r"\$([\d.,]+[kKmM]?)\s*/\s*\$([\d.,]+[kKmM]?)", text)
        c = found.get(cid, {"id": cid})
        c.update({k: v for k, v in {
            "rate_per_1k": money(rate.group(1)) if rate else None,
            "budget_spent": money(budget.group(1)) if budget else None,
            "budget_total": money(budget.group(2)) if budget else None,
            "card_text": text[:400],
        }.items() if v is not None})
        words = [l for l in lines if not l.startswith("$") and not re.fullmatch(r"\d+[hdwm]?|\d+", l)]
        if words and "title" not in c:
            c["title"] = max(words[:4], key=len)
        found[cid] = c
    return found


# ---------- step 3: sitemap + per-campaign markdown pages ----------
# The Discover pages only list ~200 campaigns. sitemap-campaigns.xml lists every live one
# (786 on Dec 12, 2026) and each has a plain-text page at /c/campaigns/<id>.md.

SITEMAP = "https://contentrewards.com/sitemap-campaigns.xml"
MD_MAX_PER_RUN = int(os.environ.get("CLIPRADAR_MD_MAX", "250"))
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def sitemap_ids():
    xml = fetch(SITEMAP)
    return list(dict.fromkeys(re.findall(r"/c/campaigns/(" + UUID + r")", xml)))


def md_field(text, key):
    m = re.search(r"^- " + key + r": (.*)$", text, re.M)
    return re.sub(r"\\(.)", r"\1", m.group(1)).strip() if m else None


def parse_md(cid, text, now_dt):
    """Campaign record from a /c/campaigns/<id>.md page. None if it is not a campaign page."""
    title = md_field(text, "Campaign")
    if not title or text.lstrip().startswith("<"):
        return None
    brand = md_field(text, "Brand") or ""
    brand = re.sub(r"^\[([^\]]*)\]\(.*$", r"\1", brand)
    model = (md_field(text, "Payout model") or "").lower()
    rate_s = md_field(text, "Rate") or ""
    total = money(md_field(text, "Budget") or md_field(text, "Pool budget"))
    left = money(md_field(text, r"Budget left \(estimate\)"))
    if left is None and "pool" in model:
        left = total  # a pool is split by views at the end, so all of it is still on offer
    cats = [c.strip() for c in (md_field(text, "Categories") or "").split(",") if c.strip()]
    plats = [p.strip().lower() for p in (md_field(text, "Platforms") or "").split(",") if p.strip()]
    maxes = [money(x) for x in re.findall(r"max payout \$([\d,.]+)", text)]
    launched = None
    m = re.match(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4})", md_field(text, "Launched") or "")
    if m and m.group(1) in MONTHS:
        d = datetime(int(m.group(3)), MONTHS[m.group(1)], int(m.group(2)), tzinfo=timezone.utc)
        # The page gives a date only. For the last two days keep first_seen (more exact) instead.
        if (now_dt - d).total_seconds() > 2 * 86400:
            launched = d.isoformat(timespec="seconds")
    return {
        "id": cid, "title": title, "brand": brand or None,
        "type": "pool" if "pool" in model else ("cpm" if "1,000" in model else (model or None)),
        "category": cats[0] if cats else None, "categories": cats,
        "rate_per_1k": money(rate_s) if "$" in rate_s else None,
        "geo_priced": "audience country" in rate_s or "audience country" in text,
        "budget_total": total, "budget_left": left,
        "budget_spent": round(total - left, 2) if total is not None and left is not None else None,
        "creators": None, "max_payout": max(maxes) if maxes else None,
        "platforms": plats, "launched_at": launched, "status": md_field(text, "Status"),
        "source": "contentrewards", "detail": "md",
        "url": f"https://contentrewards.com/c/campaigns/{cid}",
    }


def from_sitemap(have, prev, now):
    """Campaigns that Discover did not show. Fetches at most MD_MAX_PER_RUN pages per run,
    new ids first and then the stalest, and reuses the previous record for the rest."""
    from concurrent.futures import ThreadPoolExecutor
    ids = [i for i in sitemap_ids() if i not in have]
    if not ids:
        return {}
    now_dt = datetime.fromisoformat(now)
    ids.sort(key=lambda i: prev.get(i, {}).get("md_checked", ""))  # never checked sorts first
    todo, rest = ids[:MD_MAX_PER_RUN], ids[MD_MAX_PER_RUN:]

    def one(cid):
        text = fetch(f"https://contentrewards.com/c/campaigns/{cid}.md", tries=2)
        c = parse_md(cid, text, now_dt) if text else None
        if c:
            c["md_checked"] = now
        return cid, c

    out = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for cid, c in ex.map(one, todo):
            if c:
                out[cid] = c
            elif cid in prev:
                out[cid] = prev[cid]
    for cid in rest:
        if cid in prev:
            out[cid] = prev[cid]
    print(f"sitemap: {len(ids)} not on Discover, fetched {len(todo)}, kept {len(out)}", file=sys.stderr)
    return out


def main():
    os.makedirs(DATA, exist_ok=True)
    os.makedirs(DEBUG, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    campaigns = {}
    for i, (source, url) in enumerate(SOURCES):
        html = fetch(url)
        with open(os.path.join(DEBUG, f"{source}-{i}.html"), "w", encoding="utf-8") as f:
            f.write(html)
        structured = from_payload(next_payload_text(html))
        cards = from_cards(html)
        print(f"{url}: {len(html)} bytes, {len(structured)} structured, {len(cards)} cards", file=sys.stderr)
        for cid, c in {**cards, **structured}.items():
            merged = {**cards.get(cid, {}), **{k: v for k, v in structured.get(cid, {}).items() if v is not None}}
            merged.update(source=source, url=f"https://contentrewards.com/c/campaigns/{cid}")
            if "/ugc" in url:
                merged.setdefault("type", "UGC")
            old = campaigns.get(cid, {})
            campaigns[cid] = {**old, **merged}
        time.sleep(2)

    for c in campaigns.values():
        if c.get("budget_left") is None and c.get("budget_total") is not None and c.get("budget_spent") is not None:
            c["budget_left"] = max(c["budget_total"] - c["budget_spent"], 0)

    # first_seen from the previous snapshot
    snap_path = os.path.join(DATA, "campaigns.json")
    prev = {}
    if os.path.exists(snap_path):
        with open(snap_path, encoding="utf-8") as f:
            prev = {c["id"]: c for c in json.load(f).get("campaigns", [])}

    if campaigns:  # only extend a working scrape; the sitemap must never mask a broken Discover parse
        try:
            campaigns.update(from_sitemap(campaigns, prev, now))
        except Exception as e:  # noqa: BLE001
            print(f"sitemap step failed, continuing with Discover only: {e}", file=sys.stderr)
    from datetime import timedelta
    # On the very first run we cannot know what is new, so treat everything as a week old.
    default_seen = now if prev else (datetime.now(timezone.utc) - timedelta(days=7)).isoformat(timespec="seconds")
    for cid, c in campaigns.items():
        c["first_seen"] = prev.get(cid, {}).get("first_seen", default_seen)
        c["last_seen"] = now

    out = {"scraped_at": now, "count": len(campaigns), "campaigns": list(campaigns.values())}
    if not campaigns:
        print("No campaigns parsed. Keeping previous snapshot; see debug/ HTML.", file=sys.stderr)
        sys.exit(2)
    with open(snap_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    hist_p = os.path.join(DATA, "history.jsonl")
    keep = []
    if os.path.exists(hist_p):  # keep 3 days so the repo stays small
        cutoff = (datetime.now(timezone.utc).timestamp() - 3 * 86400)
        with open(hist_p, encoding="utf-8") as f:
            for line in f:
                try:
                    if datetime.fromisoformat(json.loads(line)["t"]).timestamp() >= cutoff:
                        keep.append(line)
                except Exception:  # noqa: BLE001
                    pass
    with open(hist_p, "w", encoding="utf-8") as f:
        f.writelines(keep)
        for c in campaigns.values():
            f.write(json.dumps({"t": now, "id": c["id"], "spent": c.get("budget_spent"), "left": c.get("budget_left"),
                                "creators": c.get("creators")}) + "\n")
    print(f"saved {len(campaigns)} campaigns", file=sys.stderr)


if __name__ == "__main__":
    main()
