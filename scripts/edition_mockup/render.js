// Draws the mockup's cover, prints the PDF and screenshots the EPUB pages. See build.py.
const {chromium}=require('playwright');const fs=require('fs');const D=require('path').resolve(process.argv[2]);
(async()=>{const b=await chromium.launch();
const c=await b.newPage({viewport:{width:1600,height:2400}});
await c.goto('file://'+D+'/cover.html');await c.waitForTimeout(600);
await c.screenshot({path:D+'/img/cover.jpg',type:'jpeg',quality:90});
const p=await b.newPage();await p.goto('file://'+D+'/print.html');await p.waitForTimeout(800);
await p.pdf({path:D+'/The Hours (print mockup).pdf',preferCSSPageSize:true,printBackground:true});
fs.mkdirSync(D+'/shots',{recursive:true});
for (const f of fs.readdirSync(D+'/epub/OEBPS/text').filter(f=>!/^(nav|cover)/.test(f))){
  const q=await b.newPage({viewport:{width:390,height:780},deviceScaleFactor:2});
  await q.goto('file://'+D+'/epub/OEBPS/text/'+f);await q.waitForTimeout(500);
  const n=await q.evaluate(()=>document.body.children.length);
  for(let k=0;k<n;k++){
    await q.evaluate(k=>{[...document.body.children].forEach((e,j)=>e.style.display=j==k?'':'none');document.body.style.background='#fbf7ef';document.body.style.paddingTop='28px'},k);
    await q.screenshot({path:`${D}/shots/${f.replace('.xhtml','')}-${String(k).padStart(2,'0')}.png`})}
}
await b.close()})();
