// node outlier-desk/page/test_page.mjs : the page's learning must agree with learn.py
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import assert from 'node:assert';
const here = new URL('.', import.meta.url).pathname;
(0, eval)(readFileSync(here + 'learn.js', 'utf8'));
const posts = []; let seed = 5; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
for (let i = 0; i < 60; i++) { const hook = ['question', 'number', 'story'][i % 3]; posts.push({ platform: i % 2 ? 'tiktok' : 'instagram', views: Math.round(1000 * 2 ** (rnd() * 2 + (hook === 'question' ? 2 : 0))), tags: { hook } }); }
const mine = deskLearn.learn(posts), py = JSON.parse(execFileSync('python3', ['-c', `
import json,sys,statistics as st
sys.path.insert(0, ${JSON.stringify(here + '..')})
import learn
ps=json.loads(sys.stdin.read())
for p in ps:
    p['base']=st.median(q['views'] for q in ps if q['platform']==p['platform']); p['account']='me'
print(json.dumps(learn.learn(ps)))`], { input: JSON.stringify(posts) }));
for (const l of mine) { const o = py[l.platform][l.name]; assert(Math.abs(o.effect - l.effect) < 0.002, l.name); assert.equal(o.verdict, l.verdict, l.platform + l.name); }
assert(mine.some(l => l.verdict === 'do more' && l.name === 'hook=question'));
assert(deskLearn.learn(posts.slice(0, 6)).every(l => l.verdict === 'too early'));
console.log('page learning agrees with learn.py on', mine.length, 'choices');
