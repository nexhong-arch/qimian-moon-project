await openPcb(); const R=eda.pcb_Drc; const t=Date.now(); out.r=await T(()=>R.check(true,false,true),A.ms||80000); out.drcms=Date.now()-t; return out;
