const A=__CLI__.args,out={bad:[]}; const T=async(f,ms=20000)=>{try{const r=await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('超时'),ms))]); return r===undefined?null:r}catch(e){out.bad.push(typeof e==='string'?e:JSON.stringify(e,Object.getOwnPropertyNames(e||{})).slice(0,400)); return null}};
const D=eda.dmt_EditorControl,PCB='07acb5ff5e9b5d0c'; const t0=Date.now();
const openPcb=async()=>{const tab=await T(()=>D.openDocument(PCB)); await T(()=>D.activateDocument(tab)); out.ready=await T(()=>D.waitForDocumentReady(PCB,15000)); return tab};
