import assert from "node:assert"; import test from "node:test";
import { rank, gaps } from "../deploy/rank.js"; import { csv, esc, kind, lookup, report } from "../deploy/view.js";
const src = [["lawdir.ca", 9, 20, .9, .5, "Law Directory", "Directory"], ["spam.com", 400, 90000, .01, .004, "", ""], ["bar.ca", 5, 9, 1, .6, "Bar", "Association"]];
const biz = [["A", "a.ca", "Guelph", "ON", 3, [0, 1]], ["B", "b.ca", "Guelph", "ON", 2, [0, 1, 2]], ["C", "c.ca", "London", "ON", 1, [2]], ["=Me<b>", "me.ca", "Guelph", "ON", 1, [2]], ["D", "d.ca", "Calgary", "AB", -1, []]];
const d = { trade: "lawyers", one: "law firm", many: "law firms", src, biz };
test("ranks peers, drops spam, never counts the business itself", () => {
  const g = gaps(d, biz[3]);
  assert.deepEqual(g.missing.map(r => r.s), [0]); assert.deepEqual(g.have.map(r => r.s), [2]);
  assert.deepEqual([g.missing[0].city, g.missing[0].prov, g.missing[0].peers], [2, 2, ["A", "B"]]);
  assert.equal(rank(d, "Calgary", "AB").length, 0);
});
test("output is escaped and thin results are not sold", () => {
  const h = lookup(d, biz[3], "BUYME"); assert(!h.includes("<b>Me") && !h.includes("=Me<b>") && !h.includes("BUYME") && h.includes("wouldn't sell"));
  assert(report(d, biz[3]).includes("&lt;b&gt;")); assert(lookup(d, biz[4], "").includes("no website linking"));
  assert(csv(d, biz[3]).split("\r\n").length === 2);
});
test("kinds", () => { assert.equal(kind("bestlawyers.com", "Best Lawyers"), "Directory"); assert.equal(kind("drla.ca", "Durham Region Law Association"), "Association"); assert.equal(kind("x.ca", "Medicard"), ""); });
