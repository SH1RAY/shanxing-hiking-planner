const {chromium}=require('playwright'), path=require('path'), fs=require('fs'), assert=require('node:assert/strict'), {pathToFileURL}=require('url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true,args:['--disable-background-networking']});
 try{
  const result=[];
  for(const width of [320,390,1280]){
   const p=await b.newPage({viewport:{width,height:900},offline:true});const errors=[];
   p.on('dialog',d=>d.accept());p.on('pageerror',e=>errors.push(e.message));p.setDefaultTimeout(4000);
   await p.goto(pathToFileURL(path.resolve(process.argv[2])).href);
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   const inputs=p.locator('[data-mass]');
   assert.equal(await inputs.count(),55);
   await inputs.evaluateAll(items=>items.forEach(i=>i.click()));
   const tally=await p.locator('.tally').allTextContents();
   for (let text of tally) assert.match(text,/55 \/ 55.*8\.268 kg/);
   await p.reload();assert.equal(await p.locator('[data-mass]:checked').count(),55);
   await p.locator('[data-action=clear]').first().click();assert.equal(await p.locator('[data-mass]:checked').count(),0);
   for(let [i,needle] of ['15:40','停止自动估时','10 分钟','9.694 kg'].entries()){
     await p.locator('[data-sim]').nth(i).click();
     assert((await p.locator('.simmsg.selected').innerText()).includes(needle));
   }
   await p.locator('.entry input').first().fill('临时联系电话');await p.reload();
   assert.equal(await p.locator('.entry input').first().inputValue(),'');
   const pictures=p.locator('.view-trigger img');
   assert.equal(await pictures.count(),3);await p.waitForFunction(()=>[...document.querySelectorAll('.view-trigger img')].every(el=>el.naturalWidth>0));
   for(const viewer of await p.locator('.view-trigger').all()){
     await viewer.click();await p.locator('.grid-toggle').click();
     assert.equal(await p.locator('.full-img.lines img').count(),1);
     await p.locator('.dismiss').click();
   }
   assert.equal(await p.locator('.app-guide').count(),3);
   assert.equal(await p.locator('.learn-item').count(),16);
   await p.locator('.learn-item input').first().check();
   await p.reload();assert.equal(await p.locator('.learn-item input:checked').count(),1);
   for(const [name,val] of [['group','600'],['individual','100'],['cap','7000']]) await p.locator('[data-price='+name+']').fill(val);
   const trial=await p.locator('.extra-cost output').innerText();
   assert.match(trial,/7,419.*超出 ¥419/);
   const ids=await p.locator('.sheet').evaluateAll(ls=>ls.filter(l=>l.querySelector('.extra-cost,.viewpoint,.app-guide,.learn-item')).map(l=>l.id));
   assert.deepEqual(ids,['s2','s10','s11','s12']);
   assert.deepEqual(errors,[]);result.push({width,checks:55,mass:8268,scenarios:4,images:3,apps:3,tips:16,trial,errors});
   if(width===390)await p.screenshot({path:path.join(path.dirname(path.resolve(process.argv[2])),'mobile5.png')});
   await p.close();
  }
  fs.writeFileSync(path.join(path.dirname(path.resolve(process.argv[2])),'ui-result.json'),JSON.stringify(result,null,2));console.log(result);
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
