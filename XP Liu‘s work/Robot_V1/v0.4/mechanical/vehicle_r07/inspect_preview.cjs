const {chromium}=require('C:/Users/xpliu/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1000,height:900},deviceScaleFactor:1});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('file:///C:/Users/xpliu/ECE445/tmp/robot-shell-cad/preview-r07.html');
 const f=page.frameLocator('iframe');await f.locator('#robot-shell-r07[data-ready=true]').waitFor({timeout:45000});await page.waitForTimeout(600);
 for(const [label,file]of [['整车外观','exterior_preview.png'],['外壳拆分','exploded_preview.png'],['支架拼装','mounts_preview.png'],['支架平放打印','flat_preview.png'],['内部布局','interior_preview.png']]){
  await f.getByRole('button',{name:label,exact:true}).click();await page.waitForTimeout(400);await f.locator('#robot-shell-r07').screenshot({path:__dirname+'/'+file});
 }
 await page.setViewportSize({width:380,height:900});await page.waitForTimeout(350);
 const overflow=await f.locator('#robot-shell-r07').evaluate(e=>e.scrollWidth>e.clientWidth);
 await f.locator('#robot-shell-r07').screenshot({path:__dirname+'/mobile_preview.png'});
 console.log(JSON.stringify({errors,mobileOverflow:overflow}));await browser.close();if(errors.length||overflow)process.exit(1);
})().catch(e=>{console.error(e);process.exit(1)});
