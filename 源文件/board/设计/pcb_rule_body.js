await openPcb(); const R=eda.pcb_Drc;
out.name=await T(()=>R.getCurrentRuleConfigurationName()); out.cfg=await T(()=>R.getCurrentRuleConfiguration()); out.net=await T(()=>R.getNetRules()); out.stack=await T(()=>eda.pcb_Layer.getStackup()); const L=await T(()=>eda.pcb_Layer.getAllLayers()); out.lay=(L||[]).filter(x=>x.layerStatus!==0).map(x=>JSON.stringify(x)).slice(0,60);
const all=await T(()=>R.getAllRuleConfigurations()); out.all=(all||[]).map(x=>x.name||x);
return out;
