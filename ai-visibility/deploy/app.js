// The search box, shared by the home page and the report page.
import { esc } from "./view.js";
const cache = {}, plain = s => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const get = p => fetch("/ai-visibility/data/" + p).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
export const load = t => cache[t] ||= get(t + ".json").catch(e => { delete cache[t]; throw e; });
// Stripe's client_reference_id allows only letters, digits, - and _. Neither trades nor domains contain _.
export const ref = (trade, domain) => trade + "_" + domain.replace(/\./g, "_");
export const unref = r => /^[a-z]+(_[a-z0-9-]+){2,}$/.test(r || "") ? [r.slice(0, r.indexOf("_")), r.slice(r.indexOf("_") + 1).replace(/_/g, ".")] : null;
export async function search(box, pick, trade = "lawyers") {
  box.innerHTML = '<div class="row"><label>Type of business<select></select></label><label style="flex:2 1 300px">Business name or website<input placeholder="Start typing a name" autocomplete="off"></label></div><div id="results" aria-live="polite"></div>';
  const sel = box.querySelector("select"), q = box.querySelector("input"), res = box.querySelector("#results"); let run = 0;
  const trades = await get("trades.json");
  sel.innerHTML = trades.map(t => `<option value="${esc(t[0])}">${esc(t[1][0].toUpperCase() + t[1].slice(1))}</option>`).join("");
  if (trades.some(t => t[0] === trade)) sel.value = trade;
  const go = async () => {
    const me = ++run, w = plain(q.value.replace(/^https?:\/\//i, "").replace(/^www\./i, "")).split(/[\s/]+/).filter(Boolean); pick(null);
    if (w.join("").length < 3) return res.innerHTML = "";
    let d; try { d = await load(sel.value); } catch { return res.textContent = "The list didn't load. Try again."; }
    if (me !== run) return;
    const hits = d.biz.filter(b => { const s = plain(b[0] + " " + b[1] + " " + b[2]); return w.every(x => s.includes(x)); }).slice(0, 8);
    res.innerHTML = hits.length ? hits.map(b => `<button class="item"><b>${esc(b[0])}</b> <span class="muted small">${esc(b[2])}, ${esc(b[3])} · ${esc(b[1])}</span></button>`).join("") : '<p class="muted">No match in our list. Try fewer words or another type of business.</p>';
    res.querySelectorAll("button").forEach((e, i) => e.onclick = () => { res.innerHTML = ""; pick(d, hits[i], ref(d.trade, hits[i][1])); });
  };
  q.oninput = go; sel.onchange = go;
}
