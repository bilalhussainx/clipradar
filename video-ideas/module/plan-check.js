// The rules a plan must pass before it can become a storyboard. Used by the Ideas page and by check-plan.mjs.
const words = s => (String(s || '').match(/[\p{L}\p{N}][\p{L}\p{N}'’.,%-]*/gu) || []).length;
const plain = s => String(s || '').toLowerCase().replace(/[*“”"]/g, '').replace(/[’]/g, "'").replace(/\s+/g, ' ').trim();
export const sameLink = u => { try { const x = new URL(u); return x.hostname.replace(/^www\.|^m\./, '') + x.pathname.replace(/\/$/, '') + (x.searchParams.get('v') || ''); } catch { return ''; } };
export const LENGTH = { tiktok: [20, 80], instagram: [12, 40], youtube: [20, 60] };
const BEATS = ['hook', 'context', 'proof', 'turn', 'verdict', 'loop'];
const TEMPLATES = ['slam-type', 'number-hit', 'hud-file', 'bar-race', 'people-grid', 'route-map', 'chalk-steps', 'blueprint', 'paper-clipping', 'terminal', 'versus', 'verdict-stamp', 'star-chart', 'scope-wave', 'ridge-lines', 'paper-cut', 'ink-wash', 'paint-quote', 'glass-window', 'one-line', 'loop-ring'];
const ITEMS = { 'hud-file': [2, 5], 'bar-race': [2, 6], 'route-map': [3, 6], 'chalk-steps': [2, 4], blueprint: [2, 4], terminal: [1, 9], versus: [2, 2], 'star-chart': [3, 7] };
const BAIT = /\b(like (and|if)|comment (yes|below)|smash|follow for (more|part)|tag (someone|a friend)|wait for it|you won't believe)\b/i;

/** facts: [{ text, quote, url }]. Returns a list of plain-language problems, empty when the plan is ready. */
export function checkPlan(plan, facts = [], templates = TEMPLATES) {
  const bad = [], shots = Array.isArray(plan?.shots) ? plan.shots : [], links = new Set(facts.map(f => sameLink(f.url)).filter(Boolean));
  for (const k of ['title', 'platform', 'aspect', 'angle']) if (!plan?.[k]) bad.push(`"${k}" is missing`);
  if (String(plan?.title || '').length > 60) bad.push('the title is over 60 characters');
  if (String(plan?.angle || '').length > 240) bad.push('the angle is over 240 characters');
  if (String(plan?.verdict || '').length > 160) bad.push('the verdict is over 160 characters');
  if (!plan?.verdict) bad.push('there is no verdict of our own');
  for (const [name, h] of [['hook', plan?.hook], ['first alternate hook', plan?.alternates?.[0]], ['second alternate hook', plan?.alternates?.[1]]]) {
    if (!h?.line || !h?.picture) bad.push(`the ${name} needs a line and a picture`);
    else if (words(h.line) > 14) bad.push(`the ${name} is ${words(h.line)} words, keep it to 14`);
  }
  if (shots.length < 3 || shots.length > 20) bad.push(`there are ${shots.length} shots, the editor takes 3 to 20`);
  const total = shots.reduce((n, s) => n + (+s.seconds || 0), 0), span = LENGTH[plan?.platform];
  if (!span) bad.push('the platform must be tiktok, instagram or youtube');
  else if (total < span[0] || total > span[1]) bad.push(`it runs ${total.toFixed(0)} seconds, ${plan.platform} plans run ${span[0]} to ${span[1]}`);
  if (shots.length && shots[0].beat !== 'hook') bad.push('the first shot must be the hook');
  if (shots.length && +shots[0].seconds > 4) bad.push('the hook shot is over 4 seconds');
  if (!shots.some(s => s.beat === 'verdict')) bad.push('no shot gives our verdict');
  shots.forEach((s, i) => {
    const at = `shot ${i + 1}`, d = s.data || {}, items = Array.isArray(d.items) ? d.items : [], src = (s.sources || []).filter(x => x?.url), said = `${s.narration || ''} ${s.onscreen || ''} ${d.prefix || ''}${d.number ?? ''}${d.suffix || ''} ${items.map(x => `${x.label || ''} ${x.value ?? ''}`).join(' ')}`;
    if (!BEATS.includes(s.beat)) bad.push(`${at}: "${s.beat}" is not a beat`);
    if (!templates.includes(s.template)) bad.push(`${at}: "${s.template}" is not a template`);
    if (!(+s.seconds >= 1.5 && +s.seconds <= 20)) bad.push(`${at}: seconds must be 1.5 to 20`);
    if (!s.visual) bad.push(`${at}: say what we see`);
    if (+s.seconds && words(s.narration) / s.seconds > 3.1) bad.push(`${at}: ${words(s.narration)} words can't be said in ${s.seconds} seconds, about ${Math.floor(s.seconds * 2.6)} fit`);
    if (String(s.onscreen || '').length > 60) bad.push(`${at}: on-screen words are over 60 characters`);
    if (s.template === 'slam-type' && words(s.onscreen) > 9) bad.push(`${at}: slam-type takes up to 9 words`);
    const n = ITEMS[s.template]; if (n && (items.length < n[0] || items.length > n[1])) bad.push(`${at}: ${s.template} needs ${n[0] === n[1] ? n[0] : n.join(' to ')} items, it has ${items.length}`);
    if (s.template !== 'terminal') for (const x of items) if (String(x.label || '').length > 24) bad.push(`${at}: the label "${x.label}" is over 24 characters`);
    if (s.template === 'bar-race' && items.some(x => typeof x.value !== 'number')) bad.push(`${at}: bar-race values must be numbers`);
    if (['number-hit', 'people-grid'].includes(s.template) && typeof d.number !== 'number') bad.push(`${at}: ${s.template} needs data.number`);
    if (s.template === 'verdict-stamp' && (!d.stamp || String(d.stamp).length > 12)) bad.push(`${at}: verdict-stamp needs a stamp of up to 12 characters`);
    if (s.template === 'paper-clipping') {
      if (!d.source) bad.push(`${at}: paper-clipping needs data.source`);
      if (!facts.some(f => plain(f.quote).includes(plain(s.onscreen)) && plain(s.onscreen))) bad.push(`${at}: the clipping must be an exact quote from a checked source`);
    }
    if ((/\d/.test(said) || s.beat === 'proof') && !src.length) bad.push(`${at}: it states a figure or proof with no source`);
    for (const x of src) if (!links.has(sameLink(x.url))) bad.push(`${at}: ${x.url} is not one of the checked sources`);
    if (i && s.template === shots[i - 1].template) bad.push(`${at}: same template as the shot before it`);
    if (BAIT.test(said)) bad.push(`${at}: engagement bait`);
  });
  if (BAIT.test(plan?.caption || '')) bad.push('the caption is engagement bait');
  return bad;
}
