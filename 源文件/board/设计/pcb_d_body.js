await openPcb(); const R=eda.pcb_Drc,PP=eda.pcb_PrimitivePad;
if(A.cfg){ out.over=await T(()=>R.overwriteCurrentRuleConfiguration(A.cfg)); out.saved=await T(()=>R.saveRuleConfiguration(A.cfg,'掬月分电板',true)); out.name=await T(()=>R.getCurrentRuleConfigurationName()); out.cfg=await T(()=>R.getCurrentRuleConfiguration()); }
if(A.screws){ for(const p of await T(()=>PP.getAll())||[]) if(/^H\d$/.test(p.padNumber||'')) await T(()=>PP.delete(p.primitiveId)); out.h=[]; let i=0; for(const [x,y,d] of A.screws){ const r=await T(()=>PP.create(12,'H'+(++i),x,y,0,['ELLIPSE',d,d],'',['ROUND',d],0,0,0,false)); out.h.push(r&&[r.primitiveId,r.padNumber,r.x,r.y,JSON.stringify(r.pad),JSON.stringify(r.hole),r.metallization]); } }
return out;
