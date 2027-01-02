import gzip, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
from facts import domain, page_facts, robots_facts
from cc import Index, lines_for, surt

H = "https://a.ca/"


def test_robots():
    assert robots_facts("User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nDisallow: /wp-admin/", H)["blocked"] == ["GPTBot"]
    assert "OAI-SearchBot" in robots_facts("User-agent: *\nDisallow: /", H)["blocked"]
    assert robots_facts("User-agent: *\nDisallow: /\n\nUser-agent: OAI-SearchBot\nAllow: /", H)["blocked"].count("OAI-SearchBot") == 0
    assert robots_facts("", H)["blocked"] == []
    assert robots_facts("<!DOCTYPE html><p>404", H) is None


def test_page():
    f = page_facts('<head><title> A  B</title><meta name="robots" content="NoIndex"><meta name="description" content="Family dentist in Guelph, Ontario">'
                   '<script type="application/ld+json">{"@type":["Dentist","Organization"]}</script></head><p>Call (416) 555-0100', "", "+14165550100")
    assert (f["noindex"], f["schema"], f["phone_ok"], f["title"], f["desc"]) == (True, ["dentist"], True, "A B", True)
    g = page_facts('<div id=root></div><script>lots of words here</script>', "", "")
    assert g["words"] == 0 and g["schema"] == [] and g["phone_ok"] is None and not g["noindex"]


def test_index():
    assert domain("http://www.Foo.ca/x") == "foo.ca" and surt("foo.ca") == "ca,foo)/"
    ix = Index("ca,a)/ 2026\tcdx-0.gz\t0\t10\t1\nca,foo)/ 2026\tcdx-0.gz\t10\t10\t2\nca,zed)/ 2026\tcdx-1.gz\t0\t9\t3")
    assert ("cdx-0.gz", 10, 10) in ix.blocks("ca,foo)/") and ix.blocks("ca,mid)/") == [("cdx-0.gz", 10, 10)]
    b = b'ca,foo)/ 20261201000000 {"status":"200"}\nca,foo)/about 20261201000000 {"status":"200"}'
    assert len(lines_for(b, "ca,foo)/")) == 1
