const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('playwright');
async function printPage(){
  const [, , input,output]=process.argv;
  if (!input||!output||path.extname(output).toLowerCase()!=='.pdf'||!fs.existsSync(input))
    throw Error('用法 node print.cjs 计划.html 成品.pdf');
  const opts={headless:true,args:['--disable-background-networking']};
  let browser;
  try { browser=await chromium.launch(opts); }
  catch { browser=await chromium.launch({...opts,channel:'msedge'}); }
  try {
    const p=await browser.newPage({offline:true});
    await p.goto(pathToFileURL(path.resolve(input)).href);
    await p.emulateMedia({media:'print'});
    await p.evaluate(()=>document.fonts.ready);
    await p.pdf({path:output,format:'A4',preferCSSPageSize:true,printBackground:true,displayHeaderFooter:false});
  } finally {await browser.close();}
}
printPage().catch(e=>{console.error(e.message);process.exitCode=1});
