"""What an AI search crawler can read on a website: pure functions, no network."""
import re
from urllib.parse import urlsplit
from protego import Protego

SEARCH_BOTS = {"OAI-SearchBot": "ChatGPT search", "Claude-SearchBot": "Claude search",
               "PerplexityBot": "Perplexity", "Googlebot": "Google", "Bingbot": "Bing and Copilot"}
TRAIN_BOTS = {"GPTBot": "OpenAI training", "ClaudeBot": "Anthropic training",
              "Google-Extended": "Gemini training", "CCBot": "Common Crawl"}
GENERIC = set("""website webpage breadcrumblist imageobject searchaction readaction listitem person article
blogposting collectionpage entrypoint propertyvaluespecification postaladdress organization contactpoint
sitenavigationelement wpheader wpfooter wpsidebar question answer faqpage offer offercatalog service geocoordinates
openinghoursspecification aggregaterating rating review videoobject creativework country city place state
administrativearea geocircle itemlist product brand language quantitativevalue""".split())


def domain(u):
    try:
        h = (urlsplit(u if "//" in u else "//" + u).hostname or "").lower()
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def robots_facts(txt, home):
    """None when the file is not a real robots file (an HTML error page, for example)."""
    if re.search(r"<(html|!doctype|head|body)", txt[:800], re.I):
        return None
    rp = Protego.parse(txt)
    return {"blocked": [b for b in (*SEARCH_BOTS, *TRAIN_BOTS) if not rp.can_fetch(home, b)],
            "cf_managed": "cloudflare managed" in txt.lower()}


def page_facts(html, xrobots, phone):
    low, types = html.lower(), set()
    for block in re.findall(r"(?is)<script[^>]*ld\+json[^>]*>(.*?)</script>", html):
        for t in re.findall(r'"@type"\s*:\s*(\[[^\]]*\]|"[^"]+")', block):
            types |= {x.lower().rsplit("/", 1)[-1] for x in re.findall(r'"([^"]+)"', t)}
    types |= {x.lower() for x in re.findall(r'(?i)itemtype=["\']https?://schema\.org/(\w+)', html)}
    body = re.sub(r"(?is)<(script|style|noscript|svg|template|head)\b[^>]*>.*?</\1>", " ", html)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    robots = " ".join(m.lower() for m in re.findall(r"(?is)<meta[^>]+>", html)
                      if re.search(r'name=["\']?(robots|googlebot|bingbot)["\' >]', m, re.I)) + " " + xrobots.lower()
    d = re.sub(r"\D", "", phone)[-10:]
    desc = [m for m in re.findall(r"(?is)<meta[^>]+>", html) if re.search(r'name=["\']?description["\' ]', m, re.I)]
    return {"words": len(re.findall(r"\w{2,}", text)), "noindex": "noindex" in robots, "nosnippet": "nosnippet" in robots,
            "title": re.sub(r"\s+", " ", (re.findall(r"(?is)<title[^>]*>(.*?)</title>", html) or [""])[0]).strip()[:160],
            "desc": any(re.search(r'content=["\'][^"\']{20}', m, re.I) for m in desc),
            "schema": sorted(types - GENERIC)[:6],
            "phone_ok": (d in re.sub(r"[()\s.\-\u2010-\u2013+/]|&nbsp;", "", html)) if len(d) == 10 else None,
            "parked": bool(re.search(r"domain (is |name is )?(for sale|has expired)|buy this domain|parkingcrew|sedoparking|hugedomains", low))}
