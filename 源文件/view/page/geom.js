/* 把“小方块清单”变成三维网格；电线变成圆管；软排线变成带子。坐标全是整机坐标（mm，月亮在 0°） */
const T=THREE,b64=s=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u.buffer};
const packed=g=>{const G=new T.BufferGeometry();G.setAttribute('position',new T.BufferAttribute(new Int16Array(b64(g.v)),4));G.setAttribute('normal',new T.BufferAttribute(new Int8Array(b64(g.n)),4,true));G.setIndex(new T.BufferAttribute(g.w===2?new Uint16Array(b64(g.i)):new Uint32Array(b64(g.i)),1));G.computeBoundingSphere();G.computeBoundingBox();return G};
/* 材质：颜色, 金属度, 粗糙度, 归到哪一类 (b=电路板 p=塑料 m=金属 l=发光 q=插在插座上的插头) */
const MAT={pcb_black:['#1b1e22',0,.42,'b'],pcb_green:['#1f7a4d',0,.4,'b'],pcb_green2:['#2a6a4c',0,.4,'b'],pcb_purple:['#6b3391',0,.4,'b'],pcb_blue:['#2059a6',0,.4,'b'],pcb_white:['#dfe0dc',0,.45,'b'],pcb_white2:['#d9dcd6',0,.45,'b'],pcb_red:['#b23434',0,.42,'b'],pcb_navy:['#1c4480',0,.4,'b'],led_pcb:['#efe9dc',0,.6,'b'],
gold:['#dcb65c',1,.32,'m'],tin:['#ccd1d7',1,.38,'m'],steel:['#c3c8ce',1,.32,'m'],alu:['#d3d8dd',1,.42,'m'],cap_can:['#d3d8dd',1,.42,'m'],copper:['#d0824a',1,.36,'m'],esp_can:['#c9cdd2',1,.38,'m'],magnet:['#7d8794',1,.32,'m'],ant_cu:['#cf9450',1,.42,'m'],motor_blk:['#3a3e45',1,.46,'m'],motor_blk2:['#454a52',1,.42,'m'],
chip:['#232529',0,.5,'p'],mark:['#e4e7ea',0,.8,'p'],dark:['#0d0e10',0,.7,'p'],void:['#060708',0,1,'p'],plastic_black:['#25272b',0,.5,'p'],plastic_yellow:['#f0b922',0,.5,'p'],plastic_white:['#f0efea',0,.5,'p'],sleeve:['#f0efea',0,.5,'p'],term_green:['#35a860',0,.5,'p'],ceramic:['#cdbb9d',0,.6,'p'],ferrite:['#565a61',0,.6,'p'],ferrite2:['#767b83',0,.55,'p'],tant:['#dda947',0,.5,'p'],lens:['#fff6dc',0,.3,'p'],led_r:['#e8473c',0,.4,'p'],led_g:['#3bd877',0,.4,'p'],ant_sub:['#2a7350',0,.5,'p'],spk_body:['#2c2e33',0,.55,'p'],rubber:['#34363a',0,.9,'p'],cone:['#474a50',0,.85,'p'],glass:['#0c1016',0,.12,'p'],oled_on:['#0c1420',0,.2,'p'],fuse:['#4b9b6c',0,.5,'p'],shunt:['#34353a',0,.5,'p'],silpad:['#a9bfd1',0,.8,'p'],plug:['#e6e1d3',0,.55,'q'],plug_tin:['#ccd1d7',0,.4,'q'],pcb_tan:['#caa26a',0,.6,'p'],ptc_y:['#e8b13a',0,.45,'p'],led_on:['#fff2da',0,.4,'l']};
const lin3=h=>{const c=new T.Color(h);return [c.r,c.g,c.b]};
class Bag{
  constructor(){this.p=[];this.n=[];this.c=[];this.u=[];this.i=[]}
  tri3(a,b,c,n,col,uv){const k=this.p.length/3;this.p.push(...a,...b,...c);for(let q=0;q<3;q++){this.n.push(...n);this.c.push(...col);const v=[a,b,c][q];this.u.push(uv?v[0]/26:.002,uv?v[1]/26:.002)}this.i.push(k,k+1,k+2)}
  poly(P,n,col,uv){const k=this.p.length/3;for(const v of P){this.p.push(...v);this.n.push(...n);this.c.push(...col);this.u.push(uv?v[0]/26:.002,uv?v[1]/26:.002)}for(let q=1;q<P.length-1;q++)this.i.push(k,k+q,k+q+1)}
  box(x0,x1,y0,y1,z0,z1,col,uv,ch){const a=[x0,y0,z0],b=[x1,y1,z1],m=Math.min(x1-x0,y1-y0,z1-z0),c=ch?Math.min(.28,m*.16):0;
    for(let ax=0;ax<3;ax++){const u=(ax+1)%3,v=(ax+2)%3;for(const s of [0,1]){const w=s?b[ax]:a[ax],q=(i,j)=>{const r=[0,0,0];r[ax]=w;r[u]=i?b[u]-c:a[u]+c;r[v]=j?b[v]-c:a[v]+c;return r},n=[0,0,0];n[ax]=s?1:-1;this.poly(s?[q(0,0),q(1,0),q(1,1),q(0,1)]:[q(0,0),q(0,1),q(1,1),q(1,0)],n,col,uv&&ax===2)}}
    if(c>0)for(let ax=0;ax<3;ax++){const u=(ax+1)%3,v=(ax+2)%3,h=Math.SQRT1_2;for(const su of [0,1])for(const sv of [0,1]){const P=(e,k)=>{const r=[0,0,0];r[ax]=e?b[ax]-c:a[ax]+c;r[u]=su?b[u]-(k?c:0):a[u]+(k?c:0);r[v]=sv?b[v]-(k?0:c):a[v]+(k?0:c);return r},n=[0,0,0];n[u]=(su?1:-1)*h;n[v]=(sv?1:-1)*h;const f=(su===sv)?[P(0,0),P(1,0),P(1,1),P(0,1)]:[P(0,1),P(1,1),P(1,0),P(0,0)];this.poly(su===sv?f:f,n,col)}}}
  ring(x,y,d,z0,z1,d0,col,seg,uv){const N=seg||(d>12?48:d>5?28:16),R=d/2,r=(d0||0)/2,A=[];for(let i=0;i<=N;i++){const a=i/N*Math.PI*2;A.push([Math.cos(a),Math.sin(a)])}
    const wall=(q,sg)=>{const k=this.p.length/3;for(const [c,s] of A)for(const z of [z0,z1]){this.p.push(x+q*c,y+q*s,z);this.n.push(sg*c,sg*s,0);this.c.push(...col);this.u.push(.002,.002)}for(let i=0;i<N;i++){const o=k+2*i;sg>0?this.i.push(o,o+2,o+3,o,o+3,o+1):this.i.push(o,o+3,o+2,o,o+1,o+3)}};wall(R,1);if(r>0)wall(r,-1);
    for(const s of [0,1]){const z=s?z1:z0,k=this.p.length/3,n=s?1:-1;for(const [c,q] of A){for(const e of [r,R]){this.p.push(x+e*c,y+e*q,z);this.n.push(0,0,n);this.c.push(...col);this.u.push(uv?(x+e*c)/26:.002,uv?(y+e*q)/26:.002)}}for(let i=0;i<N;i++){const o=k+2*i;s?this.i.push(o,o+1,o+3,o,o+3,o+2):this.i.push(o,o+3,o+1,o,o+2,o+3)}}}
  xf(k0,f,g){for(let k=k0;k<this.p.length;k+=3){const a=f(this.p[k],this.p[k+1],this.p[k+2]);this.p[k]=a[0];this.p[k+1]=a[1];this.p[k+2]=a[2];const b=(g||f)(this.n[k],this.n[k+1],this.n[k+2],1);this.n[k]=b[0];this.n[k+1]=b[1];this.n[k+2]=b[2]}}
  geo(){const G=new T.BufferGeometry();G.setAttribute('position',new T.Float32BufferAttribute(this.p,3));G.setAttribute('normal',new T.Float32BufferAttribute(this.n,3));G.setAttribute('color',new T.Float32BufferAttribute(this.c,3));G.setAttribute('uv',new T.Float32BufferAttribute(this.u,2));G.setIndex(this.i);G.computeBoundingSphere();G.computeBoundingBox();return G}
}
const rot2=(a,x,y)=>[x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a)];
/* 一个模块 → 几个网格（已经摆到整机坐标）。tx：自己画的板有真实板面贴图，正反面和板边各取图上自己那一块，单独放进 f */
function moduleGeo(M,tx){
  const B={f:new Bag,b:new Bag,p:new Bag,m:new Bag,l:new Bag,q:new Bag},A=M.A;
  for(const q of M.p){const mt=MAT[q[1]]||MAT.chip,fx=tx&&q[0]==='m'&&q[1]==='pcb_green',g=fx?B.f:B[mt[3]],col=lin3(mt[0]),uv=mt[3]==='b',k0=g.p.length,t=q[0];
    if(t==='b'){g.box(q[2],q[3],q[4],q[5],q[6],q[7],col,uv,mt[3]!=='b'&&Math.min(q[3]-q[2],q[5]-q[4],q[7]-q[6])>.75)}
    else if(t==='q'){const [cx,cy,lr,lt,a,z0,z1]=q.slice(2,9),r=a*Math.PI/180;g.box(-lr/2,lr/2,-lt/2,lt/2,z0,z1,col,uv,Math.min(lr,lt,z1-z0)>.75);g.xf(k0,(x,y,z,n)=>{const [u,v]=rot2(r,x,y);return n?[u,v,z]:[u+cx,v+cy,z]},(x,y,z)=>{const [u,v]=rot2(r,x,y);return [u,v,z]})}
    else if(t==='c')g.ring(q[2],q[3],q[4],q[5],q[6],q[8]||0,col,0,uv);
    else if(t==='y'){const [x,z,d,y0,y1]=q.slice(2,7);g.ring(0,0,d,0,y1-y0,0,col);g.xf(k0,(a,b,c)=>[a+x,c+y0,-b+z],(a,b,c)=>[a,c,-b])}
    else if(t==='p'){const [cx,cz,w,h,y0,y1]=q.slice(2,8),R=h/2,n=14,P=[];for(const s of [1,-1])for(let i=0;i<=n;i++){const a=-Math.PI/2+i/n*Math.PI;P.push([s*(w/2-R)+s*R*Math.cos(a),s*R*Math.sin(a),s*Math.cos(a),s*Math.sin(a)])}
      const N=P.length;for(let i=0;i<N;i++){const a=P[i],b=P[(i+1)%N],k=g.p.length/3;for(const [e,y] of [[a,y0],[b,y0],[b,y1],[a,y1]]){g.p.push(cx+e[0],y,cz+e[1]);g.n.push(e[2],0,e[3]);g.c.push(...col);g.u.push(.002,.002)}g.i.push(k,k+2,k+1,k,k+3,k+2)}
      g.poly(P.map(e=>[cx+e[0],y0,cz+e[1]]),[0,-1,0],col);g.poly(P.slice().reverse().map(e=>[cx+e[0],y1,cz+e[1]]),[0,1,0],col)}
    else if(t==='o'){const [cx,cy,a,b,z0,z1]=q.slice(2,8);g.ring(0,0,1,z0,z1,0,col,40);g.xf(k0,(x,y,z)=>[x*a+cx,y*b+cy,z],(x,y,z)=>{const l=Math.hypot(x/a,y/b,z)||1;return [x/a/l,y/b/l,z/l]})}
    else if(t==='m'){const G=packed(q[2]),P=G.attributes.position,N=G.attributes.normal,k=g.p.length/3;for(let i=0;i<P.count;i++){const x=P.getX(i)/100,y=P.getY(i)/100;g.p.push(x,y,P.getZ(i)/100);g.n.push(N.getX(i),N.getY(i),N.getZ(i));if(fx){const z=N.getZ(i),u=(x-tx.x0)*tx.px,v=1-(tx.y1-y)*tx.px/tx.H;g.c.push(1,1,1);z>.5?g.u.push(u/tx.W,v):z<-.5?g.u.push((u+tx.bx)/tx.W,v):g.u.push(tx.ex/tx.W,.5)}else{g.c.push(...col);g.u.push(x/26,y/26)}}for(const i of G.index.array)g.i.push(k+i)}
  }
  for(const g of Object.values(B))g.xf(0,(x,y,z,n)=>[A[0][0]*x+A[0][1]*y+A[0][2]*z+(n?0:A[0][3]),A[1][0]*x+A[1][1]*y+A[1][2]*z+(n?0:A[1][3]),A[2][0]*x+A[2][1]*y+A[2][2]*z+(n?0:A[2][3])]);
  return B;
}
/* 板上的字：所有字画在一张大图里 */
function textAtlas(mods){
  const c=document.createElement('canvas');c.width=2048;c.height=1024;const x=c.getContext('2d'),H=44;x.font='600 34px "SF Mono",Menlo,"PingFang SC",monospace';x.fillStyle='#fff';x.textBaseline='middle';const at={};let X=6,Y=6;
  for(const M of Object.values(mods))for(const t of M.txt){const s=t[0];if(at[s])continue;const w=Math.ceil(x.measureText(s).width)+6;if(X+w>2042){X=6;Y+=H+4}x.fillText(s,X+3,Y+H/2);at[s]=[X/2048,1-(Y+H)/1024,(X+w)/2048,1-Y/1024,w/H];X+=w+6}
  const tx=new T.CanvasTexture(c);tx.colorSpace=T.SRGBColorSpace;tx.anisotropy=8;return {tx,at};
}
function textGeo(M,at){
  const p=[],n=[],u=[],c=[],I=[],A=M.A;for(const [s,x,y,z,size,rot,col] of M.txt){const a=at[s];if(!a)continue;const h=size*1.36,w=h*a[4],r=rot*Math.PI/180,k=p.length/3,cc=lin3(col);for(const [i,j] of [[0,0],[1,0],[1,1],[0,1]]){const [dx,dy]=rot2(r,(i-.5)*w,(j-.5)*h),X=x+dx,Y=y+dy,Z=z+.03;for(let q=0;q<3;q++)p.push(A[q][0]*X+A[q][1]*Y+A[q][2]*Z+A[q][3]);n.push(A[0][2],A[1][2],A[2][2]);u.push(i?a[2]:a[0],j?a[3]:a[1]);c.push(...cc)}I.push(k,k+1,k+2,k,k+2,k+3)}
  if(!I.length)return null;const G=new T.BufferGeometry();G.setAttribute('position',new T.Float32BufferAttribute(p,3));G.setAttribute('normal',new T.Float32BufferAttribute(n,3));G.setAttribute('uv',new T.Float32BufferAttribute(u,2));G.setAttribute('color',new T.Float32BufferAttribute(c,3));G.setIndex(I);return G;
}
/* 买来的小板（雷达底板、屏幕、麦克风这些）表面的花纹：装饰，不代表真实走线。自己画的四块板用的是真实贴图 */
function traceTex(){const c=document.createElement('canvas');c.width=c.height=512;const x=c.getContext('2d');x.fillStyle='#b4b4b4';x.fillRect(0,0,512,512);let r=11;const R=()=>(r=(r*16807)%2147483647)/2147483647;x.lineCap='round';x.lineJoin='round';for(let k=0;k<74;k++){x.strokeStyle=R()>.5?'#c9c9c9':'#a6a6a6';x.lineWidth=1.6+R()*2.6;let X=Math.floor(R()*32)*16+8,Y=Math.floor(R()*32)*16+8;x.beginPath();x.moveTo(X,Y);const n=2+R()*4;let d=Math.floor(R()*8);for(let i=0;i<n;i++){d=(d+[-1,0,1][Math.floor(R()*3)]+8)%8;const L=(1+Math.floor(R()*5))*16;X+=[1,1,0,-1,-1,-1,0,1][d]*L;Y+=[0,1,1,1,0,-1,-1,-1][d]*L;x.lineTo(X,Y)}x.stroke();x.fillStyle='#d8d8d8';x.beginPath();x.arc(X,Y,3.4,0,7);x.fill();x.fillStyle='#7c7c7c';x.beginPath();x.arc(X,Y,1.5,0,7);x.fill()}x.fillStyle='#b4b4b4';x.fillRect(0,506,6,6);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.RepeatWrapping;t.anisotropy=8;return t}
/* 圆管：每根线一段，编号写进顶点里，电流和高亮由一张小数据图控制 */
function wireGeo(list,seg=8){
  const p=[],n=[],c=[],s=[],I=[];
  for(const w of list){const P=[];for(let i=0;i<w.p.length;i+=3)P.push(new T.Vector3(w.p[i]/100,w.p[i+1]/100,w.p[i+2]/100));const R=w.od/2,col=lin3(w.col==='#1b1b1f'?'#2c2f36':w.col),tin=lin3('#d5d9de'),L=[0];for(let i=1;i<P.length;i++)L.push(L[i-1]+P[i].distanceTo(P[i-1]));const Lt=L[L.length-1];w.len=Lt;w.P=P;
    let N=new T.Vector3(),tg=(i)=>P[Math.min(P.length-1,i+1)].clone().sub(P[Math.max(0,i-1)]).normalize(),t0=tg(0);N.set(0,0,1);if(Math.abs(t0.z)>.8)N.set(1,0,0);N.sub(t0.clone().multiplyScalar(N.dot(t0))).normalize();const k0=p.length/3,St=[];
    const add=(q,t,r,co,sv)=>{const B=new T.Vector3().crossVectors(t,N);for(let j=0;j<=seg;j++){const a=j/seg*Math.PI*2,x=Math.cos(a),y=Math.sin(a);p.push(q.x+r*(N.x*x+B.x*y),q.y+r*(N.y*x+B.y*y),q.z+r*(N.z*x+B.z*y));n.push(N.x*x+B.x*y,N.y*x+B.y*y,N.z*x+B.z*y);c.push(...co);s.push(w.id,sv,sv/Lt)}St.push(1)};
    for(let i=0;i<P.length;i++){const t=tg(i);N.sub(t.clone().multiplyScalar(N.dot(t))).normalize();const e=Math.min(L[i],Lt-L[i]);if(i===0){add(P[i],t,R*.62,tin,L[i]);const q=P[0].clone().lerp(P[1],Math.min(1,1.3/Math.max(L[1],.01)));add(q,t,R*.62,tin,Math.min(1.3,L[1]));add(q,t,R,col,Math.min(1.3,L[1]))}else if(i===P.length-1){const q=P[i].clone().lerp(P[i-1],Math.min(1,1.3/Math.max(L[i]-L[i-1],.01)));add(q,t,R,col,Lt-1.3);add(q,t,R*.62,tin,Lt-1.3);add(P[i],t,R*.62,tin,Lt)}else add(P[i],t,R,col,L[i])}
    for(let i=0;i<St.length-1;i++)for(let j=0;j<seg;j++){const a=k0+i*(seg+1)+j,b=a+seg+1;I.push(a,b,a+1,a+1,b,b+1)}
  }
  const G=new T.BufferGeometry();G.setAttribute('position',new T.Float32BufferAttribute(p,3));G.setAttribute('normal',new T.Float32BufferAttribute(n,3));G.setAttribute('color',new T.Float32BufferAttribute(c,3));G.setAttribute('aW',new T.Float32BufferAttribute(s,3));G.setIndex(I);G.computeBoundingSphere();return G;
}
/* 软排线：槽里那段随角度滚动 */
function ribbon(F,th,n=70){const ri=F.ri,ro=F.ro,ub=(ro-ri)/2,D=Math.PI/180,pi=-(F.IN+th)*D,po=-F.OUT*D,psi=(F.LEN-Math.PI*ub+ri*pi+ro*po)/(ri+ro),P=[];
  for(let i=0;i<n;i++){const a=pi+(psi-pi)*i/(n-1);P.push([ri*Math.cos(a),-ri*Math.sin(a)])}const c=[Math.cos(psi),Math.sin(psi)],t=[-c[1],c[0]];for(let i=1;i<25;i++){const k=i/25*Math.PI,q=ri+ub-ub*Math.cos(k);P.push([c[0]*q+t[0]*ub*Math.sin(k),-(c[1]*q+t[1]*ub*Math.sin(k))])}for(let i=0;i<n;i++){const a=psi+(po-psi)*i/(n-1);P.push([ro*Math.cos(a),-ro*Math.sin(a)])}return P}
class Strip{                                                                   // 一条 7 mm 宽的带子；t0/t1 给“拆开”时拉伸用
  constructor(n,s0,t0,t1){this.n=n;this.s0=s0;this.G=new T.BufferGeometry();this.p=new Float32Array(n*6);this.nn=new Float32Array(n*6);this.a=new Float32Array(n*8);const I=[];for(let i=0;i<n-1;i++){const a=2*i;I.push(a,a+2,a+1,a+1,a+2,a+3)}this.t0=t0;this.t1=t1;this.G.setAttribute('position',new T.BufferAttribute(this.p,3));this.G.setAttribute('normal',new T.BufferAttribute(this.nn,3));this.G.setAttribute('aF',new T.BufferAttribute(this.a,4));this.G.setIndex(I);this.G.boundingSphere=new T.Sphere(new T.Vector3(0,0,30),200)}
  set(P,W,w){let s=this.s0;const n=this.n,A=new T.Vector3(),B=new T.Vector3(),C=new T.Vector3();for(let i=0;i<n;i++){const q=P[i],W0=W[i]||W[0];if(i)s+=Math.hypot(q[0]-P[i-1][0],q[1]-P[i-1][1],q[2]-P[i-1][2]);const a=P[Math.max(0,i-1)],b=P[Math.min(n-1,i+1)];A.set(b[0]-a[0],b[1]-a[1],b[2]-a[2]).normalize();B.set(...W0);C.crossVectors(A,B).normalize();for(const e of [0,1]){const k=(2*i+e),g=(e-.5)*w;this.p.set([q[0]+W0[0]*g,q[1]+W0[1]*g,q[2]+W0[2]*g],3*k);this.nn.set([C.x,C.y,C.z],3*k);this.a.set([e,s,this.t0+(this.t1-this.t0)*i/(n-1),0],4*k)}}for(const k of ['position','normal','aF'])this.G.attributes[k].needsUpdate=true;this.end=s;return this}
}
