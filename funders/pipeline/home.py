"""Home page (free tools + offer) and post-payment page."""
from shell import E, page
import lib

PAY = lib.PAY_URL

JS = r"""
const $=s=>document.querySelector(s);let meta=null,cache={};
async function J(u){if(cache[u])return cache[u];const r=await fetch(u);if(!r.ok)throw 0;return cache[u]=await r.json()}
const money=x=>x>=1e6?'$'+(x/1e6).toFixed(1)+'M':x>=1e4?'$'+Math.round(x/1e3)+'K':'$'+x.toLocaleString();
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function key(n){n=n.toLowerCase().trim();const m=n.replace(/^(the|la|le|les|an|a)\s+|^l['’]\s*/,'');if(m)n=m;for(const c of n){if(/[a-z0-9]/.test(c))return c}return '0'}
let t=null;
$('#q').addEventListener('input',e=>{clearTimeout(t);t=setTimeout(()=>search(e.target.value),200)});
async function search(q){q=q.trim();const box=$('#results');if(q.length<3){box.innerHTML='';return}
 const words=q.toLowerCase().split(/\s+/);let list=[];try{list=await J('data/n/'+key(q)+'.json')}catch(e){}
 let hits=list.filter(r=>words.every(w=>(r[1]+' '+r[2]).toLowerCase().includes(w))).slice(0,12);
 if(!hits.length&&/^\d{9}/.test(q)){box.innerHTML='<p class="muted">Search by name for now; registration-number search is coming.</p>';return}
 box.innerHTML=hits.length?hits.map(r=>`<div class="item" data-bn="${r[0]}" data-name="${esc(r[1])}"><b>${esc(r[1])}</b> <span class="muted small">${esc(r[2])}, ${r[3]}</span></div>`).join(''):'<p class="muted">No match yet. Try fewer words.</p>';
 box.querySelectorAll('.item').forEach(el=>el.onclick=()=>show(el.dataset.bn,el.dataset.name))}
async function show(bn,name){const out=$('#funders');out.innerHTML='Loading…';let d={};try{d=await J('data/d/'+bn.slice(0,3)+'.json')}catch(e){}
 const rows=d[bn]||[];$('#results').innerHTML='';
 out.innerHTML=`<h3>Who funded ${esc(name)}</h3>`+(rows.length?`<div class="tablewrap"><table><tr><th>Funder</th><th>Years</th><th class="n">Total</th></tr>${rows.map(r=>`<tr><td>${r[1]?`<a href="f/${r[1]}/">${esc(r[0])}</a>`:esc(r[0])}</td><td>${r[2].join(', ')}</td><td class="n">${money(r[3])}</td></tr>`).join('')}</table></div>`:'<p class="muted">No foundation gifts recorded for this charity in the CRA data. That usually means its funding comes from individuals, events or government, and that foundations are an untapped source.</p>')+
 `<div class="card"><b>Next step:</b> find the foundations that fund charities like ${esc(name)} but not ${esc(name)} yet. <a class="btn" href="${PAY}">Get the report for ${esc(name)} – $49</a><div class="muted small" style="margin-top:8px">At checkout, enter "${esc(name)}" as the charity name.</div></div>`}
async function cause(){const c=$('#cat').value,p=$('#prov').value,out=$('#causeout');let tz={};try{tz=await J('data/teaser.json')}catch(e){}
 const rows=tz[c+'-'+p];if(!rows){out.innerHTML='<p class="muted">Not enough data for that pair. Try a neighbouring province.</p>';return}
 out.innerHTML=`<div class="tablewrap"><table><tr><th>#</th><th>Funder</th><th class="n">Charities funded</th><th class="n">Typical gift</th></tr>${rows.map((r,i)=>`<tr><td>${i+1}</td><td>${r[1]?`<a href="f/${r[1]}/">${esc(r[0])}</a>`:esc(r[0])}</td><td class="n">${r[2]}</td><td class="n">${money(r[3])}</td></tr>`).join('')}</table></div><p class="small"><a href="c/${slug(meta.cats[c])}-${slug(meta.provs[p])}/">See the top 25 →</a></p>`}
function slug(s){return s.toLowerCase().replace(/&/g,' and ').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,80)}
(async()=>{meta=await J('data/meta.json');const cs=Object.entries(meta.cats).filter(([k])=>k!=='0210').sort((a,b)=>a[1].localeCompare(b[1]));
 $('#cat').innerHTML=cs.map(([k,v])=>`<option value="${k}">${v[0].toUpperCase()+v.slice(1)}</option>`).join('');$('#cat').value='0001';
 $('#prov').innerHTML=Object.entries(meta.provs).map(([k,v])=>`<option value="${k}">${v}</option>`).join('');$('#prov').value='ON';
 $('#cat').onchange=$('#prov').onchange=cause;cause()})();
""".replace("${PAY}", PAY)


def render(years, n_ch, n_gifts, n_givers, gslug, ch):
    y0, y1 = years[0], years[-1]
    body = f"""
<h1>Find the foundations most likely to fund your charity</h1>
<p class="lead">We analysed {n_gifts:,} grants that {n_givers:,} Canadian foundations and charities reported to the CRA for {y0}–{y1}. See who funds any charity for free, or get a ranked prospect list made for yours.</p>
<p><a class="btn" href="#lookup">Try the free lookup</a> <a class="btn alt" href="#report">See the $49 report</a> <a href="r/sample/" style="margin-left:8px">Sample report</a></p>

<div class="card" id="lookup"><h2 style="margin-top:0">Free: who funds this charity?</h2>
<p class="muted">Type a charity's name (yours, or one you admire) to see which foundations gave to it, in which years and how much.</p>
<input id="q" placeholder="e.g. Daily Bread Food Bank" autocomplete="off"><div id="results"></div><div id="funders"></div></div>

<div class="card"><h2 style="margin-top:0">Free: top funders by cause and province</h2>
<div class="row"><select id="cat" aria-label="Cause"></select><select id="prov" aria-label="Province"></select></div><div id="causeout"></div></div>

<h2 id="report">The Funder Prospect Report</h2>
<div class="grid3">
<div class="card"><div class="price">$49 <span class="muted small">CAD, one time</span></div><p>For one charity. Your report opens on this site minutes after payment, at a private link you can bookmark.</p><a class="btn" href="{PAY}">Get my report</a><p class="small"><a href="r/sample/">See a sample report</a></p></div>
<div class="card"><b>What's inside</b><ul class="list small"><li>100 foundations ranked by how many charities like yours they funded, how recently and how much</li><li>Typical and largest gift each one gives your peers</li><li>Their focus: share of giving to your cause and province</li><li>Directors and officers, location</li><li>Funders you already have, listed separately</li><li>Spreadsheet (CSV) for your pipeline</li></ul></div>
<div class="card"><b>How it compares</b><p class="small">Subscription grant databases for Canadian charities start around $54 a month on a yearly plan, or $90 month to month. This is a one-time list built from the same public CRA filings, ranked for your charity.</p><p class="small"><b>Guarantee:</b> if your report has fewer than 25 relevant new prospects, email us within 14 days for a full refund.</p></div>
</div>

<h2>How the ranking works</h2>
<p>We find your peers: charities in the same CRA category, in your province first and then across Canada, with extra weight for your city. Every funder that gave to those peers gets a score from how many peers it funded, how recently (the latest year counts most), and how focused it is on your cause and your province. Donor-advised fund platforms (such as CanadaHelps or Chimp) and foundations that give almost everything to one hospital or school are removed, because you can't apply to them.</p>

<h2>Questions</h2>
<p><b>Where does the data come from?</b> Every registered charity files a T3010 return listing its gifts to other charities. The CRA publishes these as open data. We combine three years, clean the names and rank the funders.</p>
<p><b>Does a high rank mean they will fund us?</b> No. It means they have recently funded several charities like yours. Read each funder's own guidelines; many private foundations do not take unsolicited requests, and the report flags how concentrated each one's giving is.</p>
<p><b>Why is the latest year smaller?</b> Charities file up to six months after their year end, so the CRA's latest year fills in over time.</p>
<p><b>Who is behind this?</b> Bilal Hussain, a software engineer in Toronto. Email <a href="mailto:collaboration@bilalhussain.dev">collaboration@bilalhussain.dev</a>.</p>
<script>{JS}</script>"""
    return page("Funder Finder Canada: find foundations that fund charities like yours",
                f"Free lookup of who funds any Canadian charity, from {n_gifts:,} grants reported to the CRA in {y0}–{y1}. Ranked $49 funder prospect report for your charity.",
                body, "", schema={"@context": "https://schema.org", "@type": "Product", "name": "Funder Prospect Report (Canada)",
                                  "offers": {"@type": "Offer", "price": "49", "priceCurrency": "CAD", "url": PAY}})


def thanks():
    js = r"""
const s=new URLSearchParams(location.search).get('s')||'';const st=document.getElementById('st');
async function h(x){const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x));return [...new Uint8Array(b)].map(v=>v.toString(16).padStart(2,'0')).join('').slice(0,24)}
(async()=>{if(!s.startsWith('cs_')){st.textContent='We could not read your order number. Your report will arrive by email within 24 hours.';return}
 const id=await h(s);const url='../r/'+id+'/';let n=0;
 const kick=()=>fetch('../kick?s='+id,{cache:'no-store'}).catch(()=>{});kick();setTimeout(kick,90000);setTimeout(kick,600000);
 document.getElementById('link').innerHTML=`Your report's permanent address: <a href="${url}">${location.origin}/funders/r/${id}/</a> (bookmark it).`;
 async function poll(){n++;try{const r=await fetch(url+'?t='+Date.now(),{cache:'no-store'});if(r.ok){location.href=url;return}}catch(e){}
  st.textContent=n<4?'Building your report… this usually takes 2 to 10 minutes.':'Still working. You can close this page: the link below will work as soon as it is ready.';
  if(n<120)setTimeout(poll,30000)}poll()})();"""
    body = f"""<h1>Thank you. Your report is on its way.</h1><div class="card"><p id="st">Checking…</p><p id="link" class="small"></p></div>
<p class="muted small">Nothing happening after an hour? Email <a href="mailto:collaboration@bilalhussain.dev">collaboration@bilalhussain.dev</a> and we will send it by hand.</p><script>{js}</script>"""
    return page("Thank you – Funder Finder Canada", "Your Funder Prospect Report is being prepared.", body, "thanks/").replace('<link rel="canonical"', '<meta name="robots" content="noindex"><link rel="canonical"')
