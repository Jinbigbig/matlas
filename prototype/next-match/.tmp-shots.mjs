import { chromium } from 'playwright';
const b=await chromium.launch({headless:true,args:['--no-sandbox','--no-proxy-server']});
const ctx=await b.newContext({viewport:{width:1440,height:1000},locale:'zh-CN',timezoneId:'Asia/Shanghai'});
const p=await ctx.newPage();
const pages=[['home',''],['matches','matches/'],['preview','preview/'],['features','features/'],['odds','odds/'],['leagues','leagues/'],['screen','screen/']];
for (const [name,u] of pages){
  await p.goto('https://jinbigbig.github.io/matlas/'+u,{waitUntil:'domcontentloaded',timeout:60000}).catch(e=>console.log('goto err',u,e.message));
  await p.waitForTimeout(1200);
  await p.screenshot({path:`C:/Users/Jin/matlas/.tmp/cur_${name}.png`});
  console.log(name, await p.evaluate(()=>document.body.innerText.slice(0,120).replace(/\n/g,' | ')));
}
await b.close();
