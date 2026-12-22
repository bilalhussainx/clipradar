// node check-plan.mjs plan.json [facts.json]   exits 1 when a plan breaks a rule
import { readFileSync } from 'node:fs';
import { checkPlan } from './plan-check.js';
const read = p => JSON.parse(readFileSync(p, 'utf8'));
const [plansPath, factsPath] = process.argv.slice(2), plans = [read(plansPath)].flat(), facts = factsPath ? read(factsPath) : null;
let failed = 0;
for (const p of plans) { const bad = checkPlan(p, facts?.[p.id] || facts || p.facts || []); failed += bad.length > 0; console.log(`${bad.length ? 'FIX' : 'OK '} ${p.id}`); for (const b of bad) console.log('   - ' + b); }
process.exit(failed ? 1 : 0);
