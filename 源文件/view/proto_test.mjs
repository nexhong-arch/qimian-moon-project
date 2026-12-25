// 焊接图页的点击检查：node proto_test.mjs <网页> <输出前缀>
import {chromium} from 'playwright';
const [,,file,out]=process.argv;const url=/^https?:/.test(file)?file:'file://'+encodeURI(file);const b=await chromium.launch({channel:'chrome',headless:true});const bad=[],ok=(c,t)=>{if(!c)bad.push(t)};
await Promise.all([['m',375,740],['p',584,634],['d',1360,860]].map(async([k,w,h])=>{const p=await b.newPage({viewport:{width:w,height:h}});p.on('pageerror',e=>bad.push(k+' '+e.message));await p.goto(url);await p.waitForFunction('window.ready===1');
 const E=(f,...a)=>p.evaluate(f,...a);ok(await E(()=>document.documentElement.scrollWidth-innerWidth)<=0,k+' 横向溢出');
 // 每个编号都点一遍：说明条里的字要和表里同一行对得上
 const r=await E(()=>{const out=[];const ids=[...new Set([...document.querySelectorAll('.fr [data-w]')].map(e=>e.dataset.w))];for(const id of ids){const g=document.querySelector('.fr [data-w="'+id+'"]');g.dispatchEvent(new MouseEvent('click',{bubbles:true}));const t=document.getElementById('info').textContent,row=document.querySelector('.bt tr[data-w="'+id+'"]'),cut=row&&row.querySelector('.n').textContent,a=document.querySelector('#info a');out.push([id,t.startsWith(id+' 号线'),!!cut&&t.includes('剪 '+cut+' 毫米'),!!a&&a.getAttribute('href').endsWith('#w'+id),row.classList.contains('on')]);g.dispatchEvent(new MouseEvent('click',{bubbles:true}))}return out});
 ok(r.length===19,k+' 板上编号 '+r.length);for(const q of r)ok(q.slice(1).every(Boolean),k+' '+JSON.stringify(q));
 await p.click('#bb');ok(await E(()=>getComputedStyle(document.querySelector('.fr')).display==='none'&&getComputedStyle(document.querySelector('.scr.bk')).display!=='none'),k+' 背面没切过去');if(k==='m')await p.locator('#board').screenshot({path:out+'_m_back.png'});await p.click('#bf');
 const n=await E(()=>document.querySelectorAll('input[data-s]').length);await p.locator('input[data-s]').first().check();await p.locator('input[data-s]').nth(1).check();ok((await p.textContent('#prog')).includes('做完 2 / '+n),k+' 勾选没计数');await p.reload();await p.waitForFunction('window.ready===1');ok(await E(()=>[...document.querySelectorAll('input[data-s]')].filter(x=>x.checked).length)===2,k+' 勾选没记住');await E(()=>localStorage.clear());
 if(k==='m'){await p.reload();for(const [i,s] of ['#board','#over','#s1','#s3','#mods'].entries()){const l=p.locator(s);const bx=await l.boundingBox();await l.screenshot({path:`${out}_m_${i}.png`});console.log(s,Math.round(bx.height))}}
 await p.close()}));
console.log(bad.length?'有问题：\n'+bad.slice(0,10).join('\n'):'点击、翻面、打勾、记住：都正常');await b.close();
