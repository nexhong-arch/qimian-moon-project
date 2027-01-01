const A=__CLI__.args,out={}; const T=async(f,ms=9000)=>{try{const r=await Promise.race([f(),new Promise((_,j)=>setTimeout(()=>j('超时'),ms))]); return r===undefined?'undefined':r}catch(e){return 'ERR '+(typeof e==='string'?e:JSON.stringify(e,Object.getOwnPropertyNames(e||{})).slice(0,260))}};
const LU='0819f05c4eef4c71ace90d822a990e87';
for(const d of A.D) out[d.name]=await T(()=>eda.lib_Device.create('project',d.name,undefined,{symbol:{uuid:d.sy,libraryUuid:LU},footprintUuid:d.fp},d.desc,{designator:d.pre,addIntoBom:false,addIntoPcb:true}));
return out;
