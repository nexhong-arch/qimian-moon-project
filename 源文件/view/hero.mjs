// 出干净的产品图：node hero.mjs <网页> <输出前缀> <宽x高> <像素比> '<JSON 数组>'
// 首页图/sim.jpg：先 python build.py hero.html /tmp/hero.html，再 node hero.mjs /tmp/hero.html /tmp/xray 960x640 2 '[{"v":"xray","th":-35,"az":-62,"el":22,"led":0.4}]'，缩到 1200×800 存成 jpg
// 首页图/board.jpg：同一个 hero.html，参数换成 '[{"v":"pcb","led":0.4,"d":1.13}]'
import {chromium} from 'playwright';
const [,,file,out,wh,dpr,js]=process.argv;const [w,h]=wh.split('x').map(Number);const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-angle=metal','--enable-gpu','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:+dpr});p.on('pageerror',e=>console.log('错误',e.message));await p.goto('file://'+file);await p.waitForFunction('window.ready===1');
let i=0;for(const o of JSON.parse(js)){await p.evaluate(o=>shot(o),o);await p.waitForTimeout(120);await p.screenshot({path:`${out}${i++}.png`})}await b.close();
