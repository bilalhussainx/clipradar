// node stills.js <dir> <outprefix> t1 t2 ... : full-size PNG frames without captions (for LinkedIn document posts)
const {chromium}=require('playwright'),path=require('path'),http=require('http'),fs=require('fs');
(async()=>{const [dir,out,...ts]=process.argv.slice(2);
const srv=http.createServer((q,r)=>{const f=path.join(path.resolve(dir),decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);r.end()}else{const m={'.html':'text/html','.js':'text/javascript','.png':'image/png','.ttf':'font/ttf'}[path.extname(f)]||'application/octet-stream';r.writeHead(200,{'content-type':m});r.end(d)}})}).listen(0);
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.goto(`http://127.0.0.1:${srv.address().port}/index.html`);await p.waitForFunction(()=>window.READY===true);
let i=0;for(const t of ts){const u=await p.evaluate((t)=>{window.NOCAPS=1;render(+t);return document.getElementById('c').toDataURL('image/png')},t);fs.writeFileSync(`${out}-${String(++i).padStart(2,'0')}.png`,Buffer.from(u.split(',')[1],'base64'))}
await b.close();srv.close();process.exit(0)})()
