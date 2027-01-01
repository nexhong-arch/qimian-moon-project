await openPcb(); const R=eda.pcb_Drc; 
out.over=await T(()=>R.overwriteCurrentRuleConfiguration(A.cfg)); let q=await T(()=>R.getCurrentRuleConfiguration()); out.a=q&&q.config.Plane['Copper Zone'].copperRegion.form.multiLayerPadModel.data;
if(!out.a||out.a['1'].lineWidth<.5){ out.over2=await T(()=>R.overwriteCurrentRuleConfiguration(A.cfg.config||A.cfg)); q=await T(()=>R.getCurrentRuleConfiguration()); out.b=q&&q.config&&q.config.Plane['Copper Zone'].copperRegion.form.multiLayerPadModel.data; }
out.name=await T(()=>R.getCurrentRuleConfigurationName()); out.cfg=q; return out;
