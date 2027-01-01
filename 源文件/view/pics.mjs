// 从展示页截图。用法 node pics.mjs <掬月-整机仿真.html> <输出文件夹>；PW 指到 playwright，默认用这台机器上现成的
const PW=process.env.PW||'playwright';
const {chromium}=await import(PW);const [,,file,out]=process.argv;import {resolve} from 'path';
const cam=(a,e,d)=>`S.G.az=${a};S.G.el=${e};${d?`S.G.dist=(S.G.dist||0)*${d};`:''}`;
const L=[
['01-外观-睡前开灯',`setView('out');seek(22*60);`],
['02-透视-里面的模块',`setTab('mod');setView('xray');seek(22*60);`],
['03-全部走线',`setTab('wir');setView('wire');seek(22*60);S.home('wire');`],
['04-15V从背后进来怎么分',`setTab('wir');setView('wire');seek(22*60);sel({g:['P15']});`],
['05-5V喂哪些模块',`setTab('wir');setView('wire');seek(22*60);sel({g:['P5']});`],
['06-主板-从下面看',`setTab('mod');sel(null);setView('wire');seek(22*60);sel({m:'main'});S.G.el=-46;S.G.az=-70;S.G.d*=.78;`],
['07-电机角度和软排线',`setTab('wir');setView('xray');seek(22*60);sel({g:['MOT','ENC'],ffc:1});`],
['08-拆开',`setTab('mod');sel(null);setView('expl');seek(22*60);`],
['09-剖开',`setTab('now');sel(null);setView('cut');seek(22*60);`],
['10-最热的时候',`setTab('now');sel(null);seek(33*60);setView('heat');S.home('heat');`],
['12-五轮对抗记录',`setTab('log');sel(null);setView('expl');seek(22*60);`],
['11-当红队-C3口短路',`setTab('red');sel(null);setView('xray');scenario(10);`],
['13-四块电路板-正面',`document.querySelector('#clr').click();setTab('mod');sel(null);seek(22*60);setView('pcb');`],
['14-四块电路板-背面',`setTab('mod');sel(null);setView('pcb');flip(true);`],
['15-主板-正面放大',`setTab('mod');setView('pcb');sel({m:'main'});`]];
const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});let bad=0;
const run=async set=>{const p=await b.newPage({viewport:{width:1600,height:1000},deviceScaleFactor:1.5});p.on('pageerror',e=>{bad++;console.log('页面报错',e.message)});await p.goto('file://'+encodeURI(resolve(file)));await p.waitForFunction('window.ready===1');
 for(const [n,c] of set){await p.evaluate(c=>{const {S,U,sel,setView,setTab,seek,toggle,scenario,tour,go,setPolicy,flip}=app;eval(c)},c);await p.waitForTimeout(1500);await p.screenshot({path:`${out}/${n}.jpg`,type:'jpeg',quality:88});}await p.close()};
await Promise.all([run(L.slice(0,5)),run(L.slice(5,10)),run(L.slice(10))]);await b.close();console.log(L.length,'张',bad?'有报错':'没有报错');process.exit(bad?1:0);
