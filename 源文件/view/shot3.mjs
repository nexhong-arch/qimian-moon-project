// 样机三维页的截图和点击检查：node shot3.mjs <网页> <输出前缀>
import {chromium} from 'playwright';
const [,,file,out,only]=process.argv;const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});const errs=[];
const url=/^https?:/.test(file)?file:'file://'+encodeURI(file);
const SZ={d:[1360,860],p:[584,634],m:[375,740]};
await Promise.all(Object.entries(SZ).filter(([k])=>!only||only.includes(k)).map(async([k,[w,h]])=>{const p=await b.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>errs.push(k+' '+e.message+(e.stack||'').slice(0,300)));p.on('console',m=>{if(m.type()==='error')errs.push(k+' '+m.text().slice(0,500))});const t0=Date.now();await p.goto(url);await p.waitForFunction('window.ready===1',{timeout:30000}).catch(()=>errs.push(k+' 没有 ready'));const t1=Date.now()-t0;
 const snap=async n=>{await p.waitForTimeout(250);await p.evaluate(()=>{S.s0.ex=S.s0.exT-(S.s0.exT?.001:-.001);Object.assign(S.C,S.G)});await p.waitForTimeout(450);await p.screenshot({path:`${out}_${k}_${n}.png`})};
 await snap('0透视');await p.click('[data-v=wire]');await snap('1只看线');await p.click('[data-v=expl]');await snap('2拆开');await p.click('[data-v=cut]');await snap('3剖开');await p.click('[data-v=xray]');
 await p.evaluate(()=>location.hash='w11');await snap('4线11');await p.click('#det .nav button:nth-child(2)');await p.waitForTimeout(100);const w2=await p.evaluate(()=>UU.sel.w);await p.evaluate(()=>location.hash='s3');await snap('5第3步');await p.evaluate(()=>location.hash='m=strip');await snap('6洞洞板');await p.evaluate(()=>location.hash='m=ffc');await p.evaluate(()=>{const t=document.querySelector('#th');t.value=120;t.oninput()});await p.waitForTimeout(1200);await snap('7软排线120度');
 await p.click('#hm');await p.waitForTimeout(1200);await p.click('#tv');await snap('8从上看');
 // 在画面上点一根线的中点，看选中的是不是它
 let ok=0,n=0;for(const id of [1,5,9,17,21,30]){await p.evaluate(()=>{set3(null);S.G.el=60;Object.assign(S.C,S.G)});await p.waitForTimeout(120);const q=await p.evaluate(i=>{const w=GD.wires.find(x=>x.id===i),m=w.P[w.P.length>>1],a=S.proj(m,w.rot,[0,0,0]),r=S.cv.getBoundingClientRect(),h=S.pick(a[0],a[1]);return [r.left+a[0],r.top+a[1],h.wire||0]},id);await p.mouse.click(q[0],q[1]);await p.waitForTimeout(60);const g=await p.evaluate(()=>UU.sel&&(UU.sel.w||UU.sel.m));n++;if(g===q[2]||g===id)ok++;else console.log(k,'没点中',id,q,g,await p.evaluate(([x,y])=>document.elementFromPoint(x,y).className,q))}
 const o=await p.evaluate(()=>({ov:document.documentElement.scrollWidth-innerWidth,rows:document.querySelectorAll('.row').length}));const f=await p.evaluate(async()=>{const a=N,t=performance.now();await new Promise(r=>setTimeout(r,900));return (N-a)/((performance.now()-t)/1000)});
 console.log(k,'打开',t1,'ms 横向溢出',o.ov,'行',o.rows,'下一根→',w2,'点中',ok+'/'+n,'帧率',f.toFixed(0));await p.close()}));
if(errs.length)console.log('错误:',[...new Set(errs)].slice(0,6).join('\n---\n'));await b.close();
