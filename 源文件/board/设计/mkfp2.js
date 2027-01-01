const A=__CLI__.args,out={}; const T=async(f,ms=6000)=>{try{const r=await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('超时'),ms))]); return r===undefined?'undefined':r}catch(e){return 'ERR '+(typeof e==='string'?e:JSON.stringify(e,Object.getOwnPropertyNames(e||{})).slice(0,260))}};
const W=ms=>new Promise(r=>setTimeout(r,ms)); const M=v=>v/0.0254; const F=A.F;
out.id=await T(()=>eda.lib_Footprint.create('project',F.name,undefined,F.desc)); if(typeof out.id!=='string'||out.id.startsWith('ERR')) return out;
out.open=await T(()=>eda.lib_Footprint.openInEditor(out.id,'project')); await W(1300);
out.cur=await T(()=>eda.dmt_SelectControl.getCurrentDocumentInfo()); if(!out.cur||out.cur.uuid!==out.id){out.stop='当前文档不对'; return out;}
const E={topSolderMask:2,bottomSolderMask:2,topPasteMask:-1000,bottomPasteMask:-1000}; out.pads=[];
for(const p of F.pads){ const r=await T(()=>eda.pcb_PrimitivePad.create(p.th?12:1,p.n,M(p.x),M(p.y),0,p.s==='RECT'?['RECT',M(p.w),M(p.h),p.r||0]:[p.s,M(p.w),M(p.h)],'',p.th?['ROUND',M(p.th)]:null,0,0,0,true,0,undefined,E)); out.pads.push(typeof r==='string'?r:JSON.stringify(r).slice(0,700)); }
await W(400); out.save=await T(()=>eda.pcb_Document.save()); await W(700);
const g=await T(()=>eda.lib_Footprint.getGeometry(out.id,'project')); out.geo=g&&g.pads?g.pads.map(p=>[p.padNumber,p.shape,p.layer,p.x*.0254,p.y*.0254,p.width*.0254,p.height*.0254,(p.holeDiameter||0)*.0254]):g;
return out;
