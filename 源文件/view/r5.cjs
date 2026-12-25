/* 红蓝第 5 轮：同一夜、同一个故障，改之前(draft) 和改之后(final) 各跑一遍 */
const S=require('./engine.js'),D=require('./engine_data.json'),fs=require('fs');const t0=Date.now();
function night(policy,ev,opt={}){const s=new S.Sim(D,{policy,tweak:opt.tweak});if(opt.init)opt.init(s);const E=(ev||[]).map(e=>({...e,done:false}));for(let t=0;t<S.NIGHT.end*60;t++){for(const e of E)if(!e.done&&s.t>=e.at*60){e.done=true;e.do(s);}s.step(1);}return s;}
const min=x=>+(x/60).toFixed(1),sum=s=>({在床误记离床:min(s.k.outFalse),未知:min(s.k.unknown),没对准:min(s.k.off||0),有效监测:min(s.k.valid),心率有效:min(s.k.hrOK||0),在床:min(s.k.bed),丢记录:s.k.lost,夜里打扰:s.k.wake,重启:s.k.resets,断电保护次数:s.k.trips,C1断:s.k.c1cuts,'5V断':s.k.bkcuts,转角:Math.round(s.m.moved),夜里转:Math.round(s.m.quietMove),顶着秒:Math.round(s.k.blockT),闹钟晚:s.k.alarm===null?'没响':Math.round(s.k.alarm),鼾声:s.k.snoreT?Math.round(s.k.snoreHit/s.k.snoreT*100)+'%':'-',最低主控V:+s.k.minEsp.toFixed(2),最低雷达V:+s.k.minRad.toFixed(2),最大W:+s.k.maxP.toFixed(1),度:Object.fromEntries(Object.entries(s.k.maxT).map(([k,v])=>[k,Math.round(v)])),手机Wh:+s.wh[0].toFixed(1),坏:s.k.dead});
const C={
 '正常一夜':[],
 '半夜停电 3 分钟':[{at:220,do:s=>s.power(false)},{at:223,do:s=>s.power(true)}],
 'Wi-Fi 断 1 小时':[{at:180,do:s=>s.wifi(false)},{at:240,do:s=>s.wifi(true)}],
 '雷达断流 4 分钟':[{at:350,do:s=>s.fault('radar',true)},{at:354,do:s=>s.fault('radar',false)}],
 '枕头挡住月亮':[{at:31,do:s=>s.fault('block',true)}],
 '编码器坏了':[{at:31,do:s=>s.fault('enc',true)}],
 '主控程序卡死':[{at:150,do:s=>s.fault('hang',true)}],
 '换成 20W 手机充电头':[{at:.5,do:s=>s.adapter('w20')}],
 '换成 5V 2A 老充电头':[{at:.5,do:s=>s.adapter('v5')}],
 '软排线断一根 5V 芯':[{at:60,do:s=>s.fault('ffc',true)}],
 'C3 口被金属短路':[{at:120,do:s=>s.fault('c3short',true)}],
 '月亮缝洒进 10 ml 水':[{at:200,do:s=>s.fault('spill',true)}],
 '被子盖住 + 三口充电':[{at:10,do:s=>s.fault('blanket',true)}],
 '被子盖住 + 差的小板':[{at:1,do:s=>{s.u.badBoard=true;s.fault('blanket',true);}}],
 '停电后 Wi-Fi 也没了':[{at:220,do:s=>{s.power(false);s.wifi(false);}},{at:223,do:s=>s.power(true)}]};
const out={};for(const [k,ev] of Object.entries(C)){out[k]={};for(const p of['draft','final']){const s=night(p,ev);out[k][p]={...sum(s),log:s.log.slice(-60).map(l=>l.clock+' '+l.s)};}}
fs.writeFileSync('r5.json',JSON.stringify(out));
const show=['在床误记离床','未知','没对准','有效监测','心率有效','丢记录','夜里打扰','重启','断电保护次数','C1断','5V断','夜里转','顶着秒','闹钟晚','鼾声','最低主控V','最低雷达V','最大W','手机Wh','坏'];
if(process.argv[2]!=='-q')for(const [k,o] of Object.entries(out)){console.log('■',k);for(const p of['draft','final']){const q=o[p];console.log('  ',p==='draft'?'前':'后',show.map(x=>x+' '+q[x]).join(' | '),'| 温度 '+Object.entries(q.度).map(([a,b])=>a+b).join(' '));}}
console.log('用时',Date.now()-t0,'ms');module.exports={night,sum,C};
