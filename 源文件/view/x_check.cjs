/* 网页引擎 对 Python 程序：同样的工况，结果差多少 */
const S=require('./engine.js'),D=require('./engine_data.json'),R=require('../sim/out/x_ref.json');let mv=0,mi=0,mp=0,mt=0,n=0,at='';
for(const [set,ad] of [['cases',{V:15,on:true}],['w20',{V:9,on:true}]])for(const [k,c] of Object.entries(R[set])){const L={esp:0,radar:0,led:0,amp:0,c1:0,c2:0,c3:0,mot:0,eta1:.92,eta5:.90,...c.load},net=new S.Net(D);net.solve(L,{c1:true,c2:true,c3:true,mot:true},ad);
  for(const [nm,a,b] of R.key){const d=Math.abs(net.d(a,b)-c.V[nm]);if(d>mv){mv=d;at=k+' '+nm}}mp=Math.max(mp,Math.abs(net.Iin*ad.V-c.Pin));for(const [id,i] of Object.entries(c.I)){mi=Math.max(mi,Math.abs(net.wire(+id)-i));n++}}
console.log(`供电：8 种工况、${n} 个电流值。电压最大差 ${(mv*1000).toFixed(1)} mV（${at}），电流最大差 ${(mi*1000).toFixed(1)} mA，总功率最大差 ${mp.toFixed(2)} W`);
let ht='';for(const c of R.heat){const h=new S.Heat(D.heat),bl=c.tag==='b';if(bl)h.beta=1;for(let j=0;j<h.S.length;j++)for(let q=0;q<h.tau.length;q++)h.x[j][q]=c.p[h.S[j]]*(1-Math.exp(-c.mins*60/h.tau[q]));for(const [k,v] of Object.entries(c.T)){if(!D.heat.n[k])continue;const d=Math.abs(h.T(k,25)-v);if(d>mt){mt=d;ht=k+' '+c.mins+'min'}}}
console.log(`发热：${R.heat.length} 种工况。温度最大差 ${mt.toFixed(2)} °C（${ht}）`);
/* 整夜能量账：进去的电 = 充进设备的 + 变成热和光的 */
const s=new S.Sim(D,{policy:'final'});let heat=0,cab=0;for(let t=0;t<S.NIGHT.end*60;t++){s.step(1);const q=s.Q;for(const k in q)heat+=q[k]/3600;}
const out=s.wh.reduce((a,b)=>a+b,0);console.log(`整夜能量：充电头给出 ${s.k.wh.toFixed(1)} Wh = 充进设备 ${out.toFixed(1)} + 机器里变成热 ${heat.toFixed(1)} + 充电线和其它 ${(s.k.wh-out-heat).toFixed(1)} Wh`);
const ok=mv<.02&&mi<.02&&mp<.4&&mt<.6&&Math.abs(s.k.wh-out-heat)/s.k.wh<.06;console.log(ok?'两套程序对得上':'★对不上');process.exit(ok?0:1);
