import assert from "node:assert"; import test from "node:test";
import worker, { order } from "../deploy/worker.js"; import { ref, unref } from "../deploy/app.js";
const s = "cs_live_" + "a".repeat(40), ans = (o, st = 200) => async () => new Response(JSON.stringify(o), { status: st }), K = { STRIPE_KEY: "x" };
test("orders", async () => {
  for (const bad of ["", null, "cs_test_" + "a".repeat(40), "cs_live_../x", s + "?a"]) assert.equal((await order(bad, K, ans({})))[0], 404);
  assert.deepEqual(await order(s, {}), [200, { ref: null }]);
  assert.deepEqual(await order(s, K, ans({ payment_link: "__PLINK__", payment_status: "paid", client_reference_id: "lawyers_a_ca" })), [200, { ref: "lawyers_a_ca" }]);
  assert.equal((await order(s, K, ans({ payment_link: "__PLINK__", payment_status: "unpaid" })))[0], 402);
  assert.equal((await order(s, K, ans({ payment_link: "other", payment_status: "paid" })))[0], 404);
  assert.equal((await order(s, K, ans({}, 401)))[0], 503);
  assert.equal((await order(s, K, async () => { throw 0; }))[0], 503);
});
test("routes", async () => {
  const seen = []; globalThis.fetch = async u => { seen.push(u); return new Response("ok", { status: u.includes("none") ? 404 : 200 }); };
  const go = p => worker.fetch(new Request("https://x.dev" + p), {});
  assert.equal((await go("/ai-visibility")).status, 301); assert.equal((await go("/ai-visibility/")).status, 200);
  assert(seen[0].endsWith("__COMMIT__/ai-visibility/site/index.html"));
  assert.equal((await go("/ai-visibility/none/")).status, 404); assert.equal((await go("/ai-visibility-report/")).status, 404);
  assert.equal((await go("/ai-visibility/%2e%2e%2fREADME.md")).status, 404);
  assert.equal((await go("/ai-visibility/check?site=foo.ca")).status, 404);
});
test("order reference survives the round trip", () => { assert.deepEqual(unref(ref("lawyers", "a-b.on.ca")), ["lawyers", "a-b.on.ca"]); assert.equal(unref("x"), null); assert.equal(unref("<b>"), null); });
