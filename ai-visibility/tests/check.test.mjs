import assert from "node:assert"; import test from "node:test";
import { blocked, cleanHost, pageFacts, checkSite } from "../deploy/check.js";
test("hosts", () => {
  assert.equal(cleanHost("http://www.Foo.ca/a?b"), "foo.ca");
  for (const bad of ["", "127.0.0.1", "localhost", "a.internal", "http://[::1]/", "169.254.169.254", "foo", "file:///etc/passwd"]) assert.equal(cleanHost(bad), null, bad);
});
test("robots", () => {
  const t = "User-agent: GPTBot\nDisallow: /\n\nUser-agent: *\nDisallow: /wp-admin/";
  assert(blocked(t, "GPTBot") && !blocked(t, "OAI-SearchBot"));
  assert(blocked("User-agent: *\nDisallow: /", "OAI-SearchBot"));
  assert(!blocked("User-agent: *\nDisallow: /\nUser-agent: OAI-SearchBot\nAllow: /", "OAI-SearchBot"));
  assert(!blocked("User-agent: *\nDisallow:", "x") && !blocked("", "x"));
  assert(blocked("User-agent: a\nUser-agent: Bingbot\nDisallow: /*", "Bingbot"));
  assert(!blocked("User-agent: *\nDisallow: /\nAllow: /$", "x"));
});
test("page and full check", async () => {
  const html = '<head><title>A</title><script type="application/ld+json">{"@type":"Dentist"}</script></head><p>Bonjour été client';
  assert.deepEqual(pageFacts(html).schema, ["dentist"]); assert.equal(pageFacts(html).words, 3);
  const f = async u => u.endsWith("robots.txt") ? new Response("User-agent: OAI-SearchBot\nDisallow: /") : new Response(html);
  const r = await checkSite("foo.ca", f); assert.deepEqual(r.blocked, ["OAI-SearchBot"]); assert.equal(r.page.title, "A");
  const down = await checkSite("foo.ca", async () => { throw new Error("x"); });
  assert.equal(down.robots, "unread"); assert.equal(down.page, null); // never reported as clean
});
