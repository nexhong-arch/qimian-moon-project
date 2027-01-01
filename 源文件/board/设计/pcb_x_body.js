await openPcb(); const M=eda.pcb_ManufactureData; const b64=async f=>{ if(!f) return null; const u=new Uint8Array(await f.arrayBuffer()); let s=''; for(let i=0;i<u.length;i+=8192) s+=String.fromCharCode.apply(null,u.subarray(i,i+8192)); return {name:f.name,type:f.type,size:u.length,b64:btoa(s)} };
for(const k of A.what){ const a=(A.arg&&A.arg[k])||[]; const f=await T(()=>M[k](...a),A.ms||60000); out[k]=await T(()=>b64(f),30000); }
return out;
