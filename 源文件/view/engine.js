/* 栖眠·掬月 整机仿真引擎：电路 + 发热 + 转动 + 雷达 + 控制逻辑。展示页和自动测试用的是同一份。
   全部是仿真，不是实测；人的睡眠、心率、呼吸都是编出来的样例。时间从 22:30 起算（秒）。 */
(function(root,f){if(typeof module==='object'&&module.exports)module.exports=f();else root.SleepSim=f();})(typeof self!=='undefined'?self:this,function(){'use strict';
const clamp=(x,a,b)=>x<a?a:x>b?b:x,lin=(t,P)=>{if(t<=P[0][0])return P[0][1];for(let i=1;i<P.length;i++)if(t<=P[i][0]){const a=P[i-1],b=P[i];return a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0]);}return P[P.length-1][1];};
/* ---------------------------------------------------------------- 电路：节点法，开关/保险/恒功率负载 */
class Net{
  constructor(D){this.N=D.nodes.length;this.ix={GND:-1};D.nodes.forEach((n,i)=>this.ix[n]=i);this.R=D.R.map(r=>({a:r[0],b:r[1],r:r[2],t:r[3]}));this.byW={};this.R.forEach(r=>{if(typeof r.t==='number')this.byW[r.t]=r;});this.V=new Float64Array(this.N);this.G=new Float64Array(this.N*(this.N+1));}
  v(n){const i=this.ix[n];return i<0?0:this.V[i];}
  d(a,b){return this.v(a)-this.v(b);}
  solve(L,sw,ad){                                                                            // L: 各负载；sw: 开关状态；ad: 充电头 {V,on}
    const N=this.N,W=N+1,G=this.G,ix=this.ix;let E5=5.08;
    const ro={ptc:sw.ptcHot?400:(sw.mot===false?1e8:null),sw1:sw.c1?null:1e8,sw2:sw.c2?null:1e8,sw3:sw.c3?null:1e8,ffcV1:sw.ffcCut?1e8:null};     // 断开的才改；接通时的电阻用 elec.py 按真实铜皮算好的
    for(let pass=0;pass<3;pass++){
      for(let it=0;it<9;it++){
        G.fill(0);for(let i=0;i<N;i++)G[i*W+i]=1e-6;
        const g=(a,b,y)=>{if(a>=0)G[a*W+a]+=y;if(b>=0)G[b*W+b]+=y;if(a>=0&&b>=0){G[a*W+b]-=y;G[b*W+a]-=y;}},J=(a,b,i)=>{if(a>=0)G[a*W+N]-=i;if(b>=0)G[b*W+N]+=i;};
        for(const r of this.R){const q=(typeof r.t==='string'&&ro[r.t]!=null)?ro[r.t]:r.r;r.q=q;g(r.a,r.b,1/q);}
        const src=(p,n,E,R)=>{g(ix[p],ix[n],1/R);J(ix[n],ix[p],E/R);};
        src('ad+','GND',ad.on?ad.V:0,ad.on?.02:1e5);
        const vin=it||pass?Math.max(this.d('BI','PG'),0):ad.V,i5=L.esp+L.radar+L.led+L.amp+L.c2+L.c3;if(ad.on)src('V5','PG',E5,.012);else g(ix.V5,ix.PG,1);
        const cp=(p,n,P,vn)=>{const a=ix[p],b=ix[n],vm=Math.max(3,.45*ad.V),v0=it||pass?this.d(p,n):vn,v=Math.max(v0,vm),i=P/v,y=v0>vm?-i/v:0;g(a,b,y);J(a,b,v0>vm?i-y*v0:i);};
        if(ad.on){cp('BI','PG',E5*i5/L.eta5+.05,ad.V);if(sw.c1&&L.c1>0)cp('pd1.IN+','pd1.IN-',L.c1/L.eta1+.06,ad.V);if(sw.mot!==false)cp('VM','PG',L.mot+.02,ad.V);
          J(ix.V5E,ix.PG,L.esp);J(ix['rbase.J17_5V'],ix['rbase.J17_GND'],L.radar);for(let k=1;k<5;k++)J(ix['led'+k+'.+R'],ix['led'+k+'.-R'],L.led/4);J(ix.V5A,ix.PG,L.amp);J(ix.C2V,ix.FF,sw.c2?L.c2:0);J(ix.C3V,ix.FF,sw.c3?L.c3:0);}
        let e=0;for(let c=0;c<N;c++){let p=c,m=Math.abs(G[c*W+c]);for(let r=c+1;r<N;r++){const q=Math.abs(G[r*W+c]);if(q>m){m=q;p=r;}}if(p!==c)for(let k=c;k<=N;k++){const t=G[c*W+k];G[c*W+k]=G[p*W+k];G[p*W+k]=t;}
          const d=G[c*W+c];for(let r=c+1;r<N;r++){const f=G[r*W+c]/d;if(f!==0)for(let k=c;k<=N;k++)G[r*W+k]-=f*G[c*W+k];}}
        for(let r=N-1;r>=0;r--){let s=G[r*W+N];for(let k=r+1;k<N;k++)s-=G[r*W+k]*this.V[k];const x=s/G[r*W+r];e=Math.max(e,Math.abs(x-this.V[r]));this.V[r]=x;}
        if(e<1e-5)break;}
      const v=ad.on?this.d('BI','PG'):0,E=Math.min(5.08,v-.12);if(!ad.on||Math.abs(E-E5)<.003)break;E5=Math.max(E,.5);}                                        // 输入太低时 5V 降压跟着往下掉
    this.Iin=ad.on?(ad.V-this.v('ad+'))/.02:0;return this;}
  wire(id){const r=this.byW[id];if(!r)return 0;const f=i=>i<0?0:this.V[i];return (f(r.a)-f(r.b))/r.r;}
  res(tag){const r=this.R.find(q=>q.t===tag),f=i=>i<0?0:this.V[i];return r?(f(r.a)-f(r.b))/(r.q||r.r):0;}
}
/* ---------------------------------------------------------------- 发热：每个热源 5 个时间常数，正常/盖被子两套 */
class Heat{
  constructor(h){this.S=h.S;this.tau=h.tau;this.n=h.n;this.b=h.b;this.w=h.w;this.x=h.S.map(()=>h.tau.map(()=>0));this.beta=0;}
  step(P,dt,blanket){this.beta+=((blanket?1:0)-this.beta)*(1-Math.exp(-dt/900));for(let j=0;j<this.S.length;j++){const p=P[this.S[j]]||0,x=this.x[j];for(let k=0;k<x.length;k++)x[k]+=(p-x[k])*(1-Math.exp(-dt/this.tau[k]));}}
  one(A){let s=0;for(let j=0;j<this.S.length;j++)for(let k=0;k<this.tau.length;k++)s+=this.x[j][k]*A[j][k];return s;}
  hot(A){let m=-1e9;for(let i=0;i<A.length;i++)m=Math.max(m,this.one(A[i]));return m;}
  T(k,Ta){const a=this.n[k],b=this.b[k]||a;return a?Ta+(1-this.beta)*this.hot(a)+this.beta*this.hot(b):Ta;}                                    // 两套各取各的最热点再混合：监测点个数可以不一样
  eff(){const f=W=>W.map((p,j)=>p.map(w=>this.x[j].reduce((a,v,k)=>a+v*w[k],0)));return {n:f(this.w.n),b:f(this.w.b)};}                    // 给热图用的“等效功率”：每个热源 [远处, 近处]
}
/* ---------------------------------------------------------------- 整夜脚本（分钟，从 22:30 起） */
const NIGHT={bed:[[15,312],[320,531]],moves:[48,71,95,133,170,221,254,290,311.7,320.5,361,402,447,489,530],snore:[[100,128],[265,288]],lampFade:[30,60],turnDark:32,noise:[16,90],sunrise:[510,530],turnLit:508,alarm:530,end:540,plug:{phone:2,watch:3,buds:4}};
const ADAPT={std:{V:15,I:3,name:'45W 充电头（15V 3A）'},w20:{V:9,I:2.22,name:'20W 手机充电头（只有 9V）'},v5:{V:5,I:2,name:'老式 5V 2A 充电头'}};
const FINAL={name:'final',eta1:.95,eta5:.94,ntc:true,budget:true,limit3:true,unknown:true,buffer:true,stall:true,holdOff:true,absEnc:true,pulldown:true,time:true,noiseShape:true,encCheck:true,wdt:true,drain:true,ledCap:true,stallW:1.3,quiet:true,hint:true};
const DRAFT={name:'draft',eta1:.95,eta5:.94,ntc:false,budget:false,limit3:false,unknown:false,buffer:false,stall:false,holdOff:false,absEnc:false,pulldown:false,time:false,noiseShape:false,encCheck:false,wdt:false,drain:false,ledCap:false,stallW:5,quiet:false,hint:false};
const hhmm=s=>{let m=Math.floor(s/60)+22*60+30;m=((m%1440)+1440)%1440;return String(Math.floor(m/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0');};
class Sim{
  constructor(D,o){o=o||{};this.D=D;this.P=Object.assign({},o.policy==='draft'?DRAFT:FINAL,o.tweak||{});this.script=o.script!==false;this.net=new Net(D);this.heat=new Heat(D.heat);this.t=0;this.rng=1234567;
    this.f={};                                                                                // 当前故障
    this.env={Ta:25,adapter:'std',mains:true,wifi:true};
    this.u={lamp:0,noise:0,phone:false,watch:false,buds:false,aim:null,badBoard:false};          // 人的操作
    this.chg={phone:0,watch:0,buds:0};this.wh=[0,0,0];
    this.m={th:-90,v:0,target:-90,state:'停',tb:0,tries:0,retry:null,pw:0,moved:0,quietMove:0,leg:[]};
    this.c={up:false,boot:0,c1:false,c2:false,c3:false,led:0,ptc:false,ntcOff:-1e9,bkOff:-1e9,ledHot:0,hang:0,msg:'',tsync:true,toff:0,q:[],saved:0,resets:0,tripT:0,c1cut:false,bkcut:false,lastFrame:0,noTarget:0,encOK:true,disabled:'',alarmDone:false,hold:false,scan:0,badSince:0};
    this.r={warm:0,still:0,lock:false,target:false,frames:false,hr:0,br:0,state:'开机'};
    this.p={bed:false,move:0,snore:false,ph:0};
    this.k={outFalse:0,unknown:0,valid:0,bed:0,lost:0,sent:0,snoreT:0,snoreHit:0,wake:0,resets:0,c1cuts:0,bkcuts:0,trips:0,alarm:null,maxT:{},minEsp:9,minRad:9,maxP:0,blockT:0,dead:false,turns:0,outTrue:0,wh:0,flash:0};
    this.log=[];this.hist=[];this.nextRec=0;this.L=null;this.age=1e9;this.say('插上电源');this._boot('开机');this.k.resets=0;this.c.resets=0;this._tick(0);}
  say(s,lv){this.log.push({t:this.t,clock:hhmm(this.t),s,lv:lv||'i'});if(this.log.length>400)this.log.shift();}
  rand(){this.rng=(this.rng*1103515245+12345)&0x7fffffff;return this.rng/0x7fffffff;}
  fault(n,on,v){if(!!this.f[n]===!!on)return;this.f[n]=on?(v===undefined?true:v):false;const T={blanket:['被子盖住了整个机器','被子拿开了'],radar:['雷达数据线没信号了','雷达数据恢复'],block:['有东西挡住月亮','挡住的东西拿开了'],enc:['编码器读不到了','编码器恢复'],hang:['主控程序卡死',''],ffc:['软排线断了一根 5V 芯','软排线恢复'],c3short:['C3 口被金属短路','C3 口短路排除'],spill:['月亮缝里洒进 10 ml 水',''],hot:['房间升到 30 °C','房间回到 25 °C']}[n];if(T&&T[on?0:1])this.say(T[on?0:1],on?'f':'i');
    if(n==='hot')this.env.Ta=on?30:25;if(n==='spill'&&on){if(this.P.drain)this.say('水从泄水管流到桌面，没碰到电路','g');else{this.k.dead=true;this.say('水顺着软排线孔流到 15V 进线口，短路断电','b');}}if(n==='hang'&&on)this.c.hang=1e-3;this.age=1e9;}
  power(on){if(this.env.mains===on)return;this.env.mains=on;this.say(on?'来电了':'停电了',on?'i':'f');if(on)this._boot('来电');else{this.c.offAt=this.t;this.c.up=false;this.c.led=0;this.c.c1=this.c.c2=this.c.c3=false;this.r.warm=0;this.r.lock=false;this.m.v=0;this.m.state='停';this.m.pw=0;}this.age=1e9;}
  wifi(on){if(this.env.wifi===on)return;this.env.wifi=on;this.say(on?'Wi‑Fi 恢复':'Wi‑Fi 断了',on?'i':'f');}
  adapter(k){if(this.env.adapter===k)return;this.env.adapter=k;this.say('换成 '+ADAPT[k].name,'f');this._boot('换充电头');this.age=1e9;}
  asleep(){return this.p.bed&&this.t>2700&&this.t<30600;}
  _wake(why){if(this.asleep()){this.k.wake++;this.say('夜里被打扰：'+why,'b');}}
  _boot(why){const c=this.c;c.up=false;c.boot=3;c.c1=c.c2=c.c3=false;c.led=0;c.hold=false;c.disabled='';c.resets++;this.k.resets++;this.r.warm=0;this.r.lock=false;this.r.still=0;this.m.v=0;this.m.pw=0;this.m.state='停';this.m.tb=0;
    if(!this.P.pulldown&&this.env.mains){c.flash=3;this.k.flash+=3;this._wake('开机时灯自己亮了 3 秒');}
    if(!this.P.absEnc&&this.env.mains){this.m.leg=[-170,170];}
    if(why==='来电'&&c.offAt!=null){const off=this.t-c.offAt;if(this.P.time){c.tsync=false;c.toff=off;c.ntp=this.t+150;}else{c.tsync=false;c.toff=null;c.ntp=1e18;}this.k.lost+=this.P.buffer?0:c.q.length;if(!this.P.buffer)c.q=[];}}
  turn(a,who){this.m.target=clamp(a,-170,170);this.m.tries=0;this.m.retry=null;this.m.why=who||'';if(this.m.state!=='转'&&Math.abs(this.m.target-this.m.th)>.3)this.k.turns++;}
  /* ---------- 控制逻辑（每秒一次的“固件”） */
  _logic(dt){const c=this.c,P=this.P,t=this.t,mn=t/60,S=NIGHT,A=ADAPT[this.env.adapter];
    if(!this.env.mains||this.k.dead){c.up=false;return;}
    if(c.boot>0){c.boot-=dt;if(c.boot<=0){c.up=true;this.r.warm=0;this.say('主控开机完成'+(P.absEnc?'；角度直接从编码器读到 '+Math.round(this.m.th)+'°，不用转着找零点':'；开始转着找零点'));if(!P.absEnc&&this.m.leg.length){if(this.asleep())this._wake('月亮自己转着找零点');}}}
    if(c.flash>0)c.flash-=dt;
    if(c.hang){c.hang+=dt;if(P.wdt&&c.hang>8){this.say('看门狗 8 秒没等到程序，自动重启','g');c.hang=0;this.f.hang=false;this._boot('看门狗');}return;}
    if(!c.up)return;
    const v=A.V,avail=A.V*A.I*.92;let c1=this.u.phone,c2=this.u.watch,c3=this.u.buds,motOK=true,ledMax=1;
    /* 功率预算：先保监测，再给 C2、C3，最后 C1 */
    if(P.budget){const own=4.5+(c.led>.02?c.led*2.2:0);let left=avail-own;if(v<8){c1=c2=c3=false;motOK=false;ledMax=.2;c.disabled='充电头只有 5V：三个口、转动先关，只保监测';}
      else{const w2=this._want('watch'),w3=this._want('buds'),w1=this._want('phone');if(c2){if(left>=Math.min(w2,7.5)/.9)left-=Math.min(w2,7.5)/.9;else c2=false;}if(c3){if(left>=Math.min(w3,7.5)/.9)left-=Math.min(w3,7.5)/.9;else c3=false;}if(c1&&left<20/.95){c1=false;c.disabled='充电头功率不够：C1 先不供电';}else if(c.disabled.startsWith('充电头'))c.disabled='';}}
    else if(v<8)motOK=false;
    /* 温度保护 */
    const T1=this.heat.T('@ntc',this.env.Ta),T2=this.heat.T('@ntcb',this.env.Ta);
    if(P.ntc){if(!c.c1cut&&T1>=60&&c1){c.c1cut=true;c.ntcOff=t;this.k.c1cuts++;this.say('C1 旁边到 60 °C，先断开 C1','g');}else if(c.c1cut&&T1<=46&&t-c.ntcOff>=1200&&this._again('c1n')){c.c1cut=false;this.say('C1 凉下来了，恢复供电');this._wake('手机重新接通，响了一声');}
      if(!c.bkcut&&T2>=62&&(c2||c3)){c.bkcut=true;c.bkOff=t;this.k.bkcuts++;this.say('5V 降压旁边到 62 °C，先断开 C2、C3，灯调暗','g');}else if(c.bkcut&&T2<=50&&t-c.bkOff>=1200&&this._again('bkn')){c.bkcut=false;this.say('5V 降压凉了，C2、C3 恢复');}
      if(c.c1cut)c1=false;if(c.bkcut){c2=c3=false;ledMax=Math.min(ledMax,.3);}}
    if(this.f.c3short&&c3){if(P.limit3){if(!c.sc){c.sc=true;this.say('C3 限流开关动作，只关 C3，别的不受影响','g');}c3=false;}}else if(!this.f.c3short)c.sc=false;
    c.c1=c1;c.c2=c2;c.c3=c3;c.motOK=motOK;
    /* 灯 */
    let L=0;const sw=this.script;
    if(sw){if(mn<S.lampFade[1]&&mn>1)L=mn<S.lampFade[0]?this.u.lamp||1:lin(mn,[[S.lampFade[0],.6],[S.lampFade[1],0]]);if(mn>=312&&mn<321)L=.03;if(mn>=S.sunrise[0])L=lin(mn,[[S.sunrise[0],0],[S.sunrise[1],.6]]);}else L=this.u.lamp;
    if(L>.6){c.ledHot+=dt;if(P.ledCap&&c.ledHot>600)L=.6;}else c.ledHot=Math.max(0,c.ledHot-dt*.5);c.led=Math.min(L,ledMax);
    /* 转动 */
    if(sw&&P.hint&&c.d1&&!c.hand&&mn>=S.turnDark+4&&(!motOK||!c.encOK)){c.hand=true;this.m.th=this.m.target=90;this.say('屏幕提示“请用手把暗面转向床”，人用手转过去了（电机没通电，随手能转）','g');}
    if(sw&&P.absEnc|| sw&&!this.m.leg.length){if(mn>=S.turnDark&&!c.d1){c.d1=true;this.turn(90,'睡前把暗面和雷达转向床');this.say('睡前：暗面和雷达转向床');}if(mn>=S.turnLit&&!c.d2){c.d2=true;this.turn(-90,'叫醒前把亮面转向床');this.say('叫醒前：亮面转向床，雷达停止监测');}}
    const enc=!this.f.enc;if(!enc&&P.encCheck&&c.encOK){c.encOK=false;this.say('编码器没回应：只停转动，监测继续','g');}if(enc&&!c.encOK){c.encOK=true;}
    /* 雷达 → 在床状态 */
    const r=this.r,fr=r.frames;if(fr)c.lastFrame=t;if(r.target)c.noTarget=0;else c.noTarget+=dt;
    if(P.unknown){if(t-c.lastFrame>10)r.state='未知';else if(c.encOK&&this._aim()>50)r.state='没对准床';else if(!r.lock)r.state=r.target?'在床，正在锁定':(c.noTarget>120&&c.encOK?'可能离床':'不确定');else r.state='监测中';}
    else r.state=(!fr||!r.target)?'离床':(r.lock?'监测中':'在床，正在锁定');
    if(r.state==='没对准床'&&this.p.bed)this.k.off=(this.k.off||0)+dt;
    if(this.p.bed){this.k.bed+=dt;if(r.state==='离床'||r.state==='可能离床')this.k.outFalse+=dt;if(r.state==='未知')this.k.unknown+=dt;if(r.state==='监测中'){this.k.valid+=dt;if(r.heart)this.k.hrOK=(this.k.hrOK||0)+dt;}}else if(/离床/.test(r.state)&&t>1200)this.k.outTrue+=dt;
    /* 声音：鼾声事件 */
    const n=this.noiseOn();if(this.p.snore){this.k.snoreT+=dt;this.k.snoreHit+=dt*(n?(P.noiseShape?.85:0):.95);}
    /* 每分钟一条记录 */
    if(t>=(c.nextMin||60)){c.nextMin=(Math.floor(t/60)+1)*60;if(this.env.wifi){this.k.sent+=1+c.q.length;if(c.q.length>1)this.say('补传 '+c.q.length+' 条离线记录','g');c.q=[];}else if(P.buffer)c.q.push(t);else this.k.lost++;}
    /* 对时、闹钟 */
    if(!c.tsync&&t>c.ntp&&this.env.wifi){c.tsync=true;c.toff=0;this.say('重新对上时间','g');}
    const al=S.alarm*60+(c.tsync?0:(c.toff==null?1e18:c.toff));if(sw&&!c.alarmDone&&t>=al){c.alarmDone=true;this.k.alarm=t-S.alarm*60;this.say('闹钟响，晚了 '+Math.round(this.k.alarm)+' 秒');}
  }
  _again(k){const c=this.c;if(!this.P.quiet||!this.asleep())return true;c[k]=(c[k]||0)+1;if(c[k]===3)this.say('夜里已经重连两次，天亮前不再试，免得吵醒你','g');return c[k]<=2;}                                  // 夜里最多重连两次
  _want(k){const p=this.D.prof[k],m=this.chg[k];return lin(m,p);}
  noiseOn(){return this.script?(this.t/60>=NIGHT.noise[0]&&this.t/60<NIGHT.noise[1]?.35:0)||this.u.noise:this.u.noise;}
  /* ---------- 转动 */
  _motor(dt){const m=this.m,c=this.c,P=this.P;let tgt=m.target;const powered=this.env.mains&&!this.k.dead&&c.motOK!==false&&(c.up||(c.hang&&!P.pulldown));m.pw=0;
    if(!powered||(!c.encOK&&P.encCheck)){m.v=0;m.state=!c.encOK&&P.encCheck?'停用':'停';return;}
    if(m.leg.length){tgt=m.leg[0];if(Math.abs(tgt-m.th)<.2){m.leg.shift();tgt=m.leg.length?m.leg[0]:m.target;}}
    if((this.f.enc&&!P.encCheck)||(c.hang&&!P.pulldown)){if(Math.abs(tgt-m.th)>.2||c.hang){m.state='锁死';m.pw=P.stallW;m.v=0;this.k.blockT+=dt;return;}}
    if(m.state==='挡住停'){if(this.f.block&&!(m.retry&&this.t>=m.retry))return;if(!this.f.block||(m.retry&&this.t>=m.retry)){m.state='停';m.tb=0;m.retry=null;}}
    const night=this.asleep(),vm=night?20:40,a=60,n=Math.max(1,Math.ceil(dt/.04)),h=dt/n;let moving=false;
    for(let i=0;i<n;i++){const e=tgt-m.th;if(Math.abs(e)<.12&&Math.abs(m.v)<3){m.v=0;m.th+=e;break;}moving=true;const vd=Math.sign(e)*Math.min(vm,Math.sqrt(2*a*Math.abs(e)*.8));m.v+=clamp(vd-m.v,-a*h,a*h);let q=m.th+m.v*h;
      if(this.f.block){const b=this.f.block===true?35:this.f.block;if((m.th<=b&&q>b)||(m.th>=b&&q<b)){q=b;m.v=0;m.tb+=h;this.k.blockT+=h;if(P.stall&&m.tb>.5){m.state='挡住停';m.tries++;m.retry=m.tries<2?this.t+600:null;this.say(m.tries<2?'月亮被挡住，0.5 秒内断电；10 分钟后再试一次':'还是挡着，不再试，等人来处理','g');m.pw=0;m.th=b;return;}}else m.tb=0;}
      m.moved+=Math.abs(q-m.th);if(night)m.quietMove+=Math.abs(q-m.th);m.th=q;}
    if(moving){m.state=m.tb>0?'顶着':'转';m.pw=m.tb>0?P.stallW:.9;this.r.still=0;this.r.lock=false;}else{if(m.state==='转'){this.k.turns0=(this.k.turns0||0)+1;}m.state='停';m.pw=P.holdOff?0:.35;}
  }
  /* ---------- 人和雷达 */
  _person(dt){const p=this.p,mn=this.t/60,r=this.r;
    if(this.script){p.bed=NIGHT.bed.some(b=>mn>=b[0]&&mn<b[1]);p.snore=p.bed&&NIGHT.snore.some(b=>mn>=b[0]&&mn<b[1]);p.move=NIGHT.moves.some(x=>mn>=x&&mn<x+.2)?1:0;}
    const vr=this.net.d('rbase.J17_5V','rbase.J17_GND'),on=this.env.mains&&!this.k.dead&&vr>4.3;r.warm=on?r.warm+dt:0;const aim=this._aim();
    r.frames=on&&r.warm>5&&!this.f.radar&&this.c.up&&!this.c.hang;r.target=r.frames&&p.bed&&aim<70;
    if(p.move||!r.target||this.m.state==='转'||this.m.state==='顶着')r.still=0;else r.still+=dt;const jit=this.P.holdOff?0:(this.m.pw>0?1:0);r.jit=jit;r.lock=r.target&&r.still>60&&aim<50;r.heart=r.lock&&!jit;
    const h=this.t/3600;r.hr0=62-6*Math.sin(Math.PI*clamp(h/8.5,0,1))+2.2*Math.sin(this.t/700)+(p.move?14:0);r.br0=14-1.8*Math.sin(Math.PI*clamp(h/8.5,0,1))+.7*Math.sin(this.t/430);r.hr=r.heart?r.hr0:0;r.br=r.lock?r.br0:0;p.ph+=dt;}
  _aim(){let a=(this.m.th+90)-180;a=((a+540)%360)-180;return Math.abs(a);}                                              // 床在机器左边：雷达正对时月亮在 +90°
  /* ---------- 负载 → 电路 → 发热 */
  _elec(dt){const c=this.c,P=this.P,u=this.u,A=ADAPT[this.env.adapter],bad=u.badBoard,on=this.env.mains&&!this.k.dead;
    if(this.script){const mn=this.t/60;for(const k in NIGHT.plug)if(mn>=NIGHT.plug[k]&&!this['_p'+k]){this['_p'+k]=true;u[k]=true;this.say({phone:'手机插上 C1',watch:'手表插上 C2',buds:'耳机插上 C3'}[k]);}}
    const w1=on&&c.c1?this._want('phone'):0,w2=on&&c.c2?this._want('watch'):0,w3=on&&c.c3?this._want('buds'):0,led=on?(c.flash>0?1:(c.hang&&!P.pulldown?c.led:(c.hang?0:c.led))):0,n=this.noiseOn(),al=c.alarmDone&&this.t<NIGHT.end*60&&this.script?.45:0;
    if(on){if(c.c1)this.chg.phone+=dt/60;if(c.c2)this.chg.watch+=dt/60;if(c.c3)this.chg.buds+=dt/60;}
    const L={eta1:bad?.90:P.eta1,eta5:bad?.91:P.eta5,esp:on?(c.up?.12:.08):0,radar:on?.14:0,led:led*.4,amp:on?.012+(c.up?.33*Math.pow(Math.max(n,al),1.3):0):0,c1:w1,c2:w2/5,c3:(this.f.c3short&&c.c3)?(P.limit3?0:9):w3/5,mot:this.m.pw};this.Lnow=L;this.ledNow=led;
    const sw={c1:c.c1,c2:c.c2,c3:c.c3,mot:on,ffcCut:!!this.f.ffc,ptcHot:false};const key=[L.esp,L.radar,L.led,L.amp,L.c1/10,L.c2,L.c3,L.mot/10,on?1:0,sw.c1,sw.c2,sw.c3,sw.ffcCut,A.V,L.eta1,L.eta5];this.age+=dt;
    if(this.age>120||!this.key||key.some((x,i)=>typeof x==='number'?Math.abs(x-this.key[i])>.004:x!==this.key[i])){this.net.solve(L,sw,{V:A.V,on});this.key=key;this.age=0;}
    const I=this.net.Iin,ve=on?this.net.d('V5E','PG'):0;this.Pin=I*A.V;this.Iin=I;this.Vesp=ve;this.V15=on?this.net.d('V15','PG'):0;this.V5=on?this.net.d('V5','PG'):0;this.Vrad=on?this.net.d('rbase.J17_5V','rbase.J17_GND'):0;
    if(on&&c.up){this.k.minEsp=Math.min(this.k.minEsp,ve);this.k.minRad=Math.min(this.k.minRad,this.Vrad);}this.k.maxP=Math.max(this.k.maxP,this.Pin);
    if(on&&c.up&&(I>A.I*1.15||ve<4)){this.k.trips++;if(this.k.trips<=3||this.k.trips%50===0)this.say(I>A.I*1.15?'电流超过充电头能给的，充电头断电重来（第 '+this.k.trips+' 次）':'主控电压只剩 '+ve.toFixed(2)+'V，重启（第 '+this.k.trips+' 次）','b');this._boot('掉电');this.age=1e9;}
    if(on){this.wh[0]+=w1*dt/3600;this.wh[1]+=w2*dt/3600;this.wh[2]+=w3*dt/3600;this.k.wh+=this.Pin*dt/3600;}
    const i5=L.esp+L.radar+L.led+L.amp+L.c2+L.c3,pin=this.Pin||0,q=A.V/15;
    this.Q=on?{pd1:L.c1*(1/L.eta1-1)+(L.c1?.06:.02),bk5:i5*5*(1/L.eta5-1)+.05,main:.05+(pin/15/q)**2*.022+(L.c1/15)**2*.117+(L.c2**2+L.c3**2)*.144+(L.radar+L.led)**2*.098,inlet:(pin/15/q)**2*.036+.03,front:(L.c2**2+L.c3**2)*.015,esp:L.esp*5,amp:L.amp*5*.12+.02,foc:.05+L.mot*.12,mots:L.mot*.88,radar:L.radar*5,led:L.led*5}:{};
    this.heat.step(this.Q,dt,!!this.f.blanket);}
  _tick(dt){this._person(dt);this._logic(dt);this._motor(dt);this._elec(dt);this.t+=dt;
    if(this.t>=this.nextRec){this.nextRec=this.t+60;const T=k=>this.heat.T(k,this.env.Ta),h={t:this.t,P:this.Pin||0,c1:T('@pd1'),bk:T('@bk5'),shell:T('外壳摸到'),tray:T('charger_tray'),mid:T('midplate'),bowl:T('bowl'),part:T('partition'),rad:T('@radar'),mot:T('@mots'),br:T('bracket'),st:this.r.state,hr:this.r.hr,brt:this.r.br,led:this.ledNow||0,th:this.m.th,v5:this.Vesp||0};this.hist.push(h);if(this.hist.length>1500)this.hist.shift();for(const k of['c1','bk','shell','tray','mid','bowl','part','rad','mot','br'])this.k.maxT[k]=Math.max(this.k.maxT[k]||0,h[k]);}}
  step(dt){let n=Math.max(1,Math.ceil(dt/1));const h=dt/n;for(let i=0;i<n;i++)this._tick(h);return this;}
  temp(k){return this.heat.T(k,this.env.Ta);}
  wireI(id){return this.net.wire(id);}
  active(g){const c=this.c,up=c.up&&!c.hang;return {AUD:up&&(this.Lnow.amp>.02),MIC:up,MOT:this.m.pw>0,ENC:up&&!this.f.enc,RAD:this.r.frames,LED:this.ledNow>0,CTL:up&&(c.c1||c.c2||c.c3),I2C:up,NTC:up}[g];}
}
return {Sim,Net,Heat,NIGHT,ADAPT,FINAL,DRAFT,hhmm,lin};
});
