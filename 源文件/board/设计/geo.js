const F=__CLI__.args.f, SY=__CLI__.args.s, lib="0819f05c4eef4c71ace90d822a990e87", out={f:{},s:{}};
for(const u of F){try{out.f[u]=await eda.lib_Footprint.getGeometry(u,lib)}catch(e){out.f[u]={err:String(e.message||e)}}}
for(const u of SY){try{out.s[u]=await eda.lib_Symbol.getGeometry(u,lib)}catch(e){out.s[u]={err:String(e.message||e)}}}
return out;
