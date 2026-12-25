import {chromium} from 'playwright';
const [,,file,out]=process.argv;const b=await chromium.launch({channel:'chrome',headless:true});const p=await b.newPage();await p.goto('file://'+encodeURI(file));await p.waitForTimeout(200);await p.pdf({path:out,format:'A4',printBackground:true,preferCSSPageSize:true});await b.close();
