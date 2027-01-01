const L=await eda.dmt_Project.getAllProjectsUuid?.(); 
const u=await eda.dmt_Project.createProject('栖眠掬月-主板','qimian-moon-main',undefined,undefined,'床头机“掬月”的主板：ESP32-S3、功放、电机驱动、5V 降压和三个充电口的开关都在一块板上，其余全部插头连接；另带进线、前插口、月亮三块小板，拼在一起下单',undefined,'eprj3');
if(!u) throw new Error('没建成');
const o=await eda.dmt_Project.openProject(u); const w=await eda.dmt_Project.waitForReady(u,20000);
return {L,u,o,w,info:await eda.dmt_Project.getCurrentProjectInfo()};
