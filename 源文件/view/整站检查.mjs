// 整站检查：起一个本机小服务器，每页三种宽度，看图、链接、报错、有没有连外网、横向溢出。用法 node site.mjs <网站文件夹> <截图文件夹>
import http from 'http';import fs from 'fs';import path from 'path';
const {chromium}=await import(process.env.PW||'playwright');
const [,,root,out]=process.argv;const TY={'.html':'text/html; charset=utf-8','.jpg':'image/jpeg','.csv':'text/csv','.txt':'text/plain; charset=utf-8'};
const sv=http.createServer((q,r)=>{let f=path.join(root,decodeURIComponent(new URL(q.url,'http://x').pathname));if(f.endsWith('/'))f+='index.html';if(!f.startsWith(root)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end('no')}r.writeHead(200,{'content-type':TY[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r)});
await new Promise(r=>sv.listen(0,'127.0.0.1',r));const base=`http://127.0.0.1:${sv.address().port}/`;let bad=0;const T=(n,c,x)=>{console.log((c?'  ✓ ':'  ✗ ')+n+(c?'':'  → '+JSON.stringify(x).slice(0,400)));if(!c)bad++};
const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});const jobs=[];
for(const f of ['','moon.html','board.html'])for(const [w,h] of [[1280,860],[584,634],[375,740]])jobs.push([f,w,h]);
const one=async([f,w,h])=>{const p=await b.newPage({viewport:{width:w,height:h}}),er=[],ext=[],miss=[];p.on('pageerror',e=>er.push(e.message));p.on('console',m=>{if(m.type()==='error')er.push(m.text())});p.on('request',r=>{if(!r.url().startsWith(base)&&!/^(data|blob):/.test(r.url()))ext.push(r.url())});p.on('response',r=>{if(r.status()>=400)miss.push(r.url())});await p.goto(base+f);if(f)await p.waitForFunction('window.ready===1',null,{timeout:40000});else await p.waitForLoadState('networkidle');
 const v=await p.evaluate(async()=>({sw:document.documentElement.scrollWidth,im:[...document.images].filter(i=>!(i.complete&&i.naturalWidth)).map(i=>i.src.slice(0,80)),t:document.title,a:[...new Set([...document.querySelectorAll('a[href]')].map(e=>e.getAttribute('href')))]}));
 const dead=[];for(const a of v.a){if(a.startsWith('#')||/^(https?|mailto|data|blob):/.test(a))continue;const r=await p.request.get(new URL(a,base+f).href);if(!r.ok())dead.push(a)}
 const n=`${f||'首页'} ${w}`;const L=[[n+' 打得开，标题：'+v.t,v.t.length>2,v.t],[n+' 不横向溢出',v.sw<=w+1,v.sw],[n+' 图都在',!v.im.length,v.im],[n+' 站内链接都通',!dead.length,dead],[n+' 没报错、没缺文件、不连外网',!er.length&&!miss.length&&!ext.length,[er,miss,ext]]];
 if(f!=='board.html'){await p.waitForTimeout(f?900:200);await p.screenshot({path:`${out}/${(f||'home').replace('.html','')}_${w}.png`,fullPage:!f})}await p.close();return [L,v.a.filter(a=>/^https?:/.test(a))]};
const R=[];for(let i=0;i<jobs.length;i+=5)R.push(...await Promise.all(jobs.slice(i,i+5).map(one)));R.forEach(([L])=>L.forEach(x=>T(...x)));console.log('外面的链接：',[...new Set(R.flatMap(r=>r[1]))]);
for(const f of ['solder.html','wiring.html']){const p=await b.newPage();await p.goto(base+f);await p.waitForURL(u=>u.pathname==='/'||u.pathname==='/index.html',{timeout:8000}).then(()=>T(f+' 会跳回首页',true),e=>T(f+' 会跳回首页',false,p.url()));await p.close()}
await b.close();sv.close();console.log(bad?'★ 有没通过的 '+bad:'整站检查全部通过');process.exit(bad?1:0);
