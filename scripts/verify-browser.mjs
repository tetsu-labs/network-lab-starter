import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { resolve,extname,sep } from 'node:path';
import { question } from '../dist/learning-model.js';
import { buildQuestion,buildSolution } from '../dist/learning-build-model.js';
import { scenario } from '../dist/learning-compound-model.js';
import { topologyQuestion,topologySolutions } from '../dist/learning-topology-model.js';
const dir=resolve('dist');
const server=createServer(async(req,res)=>{
 try{
 const pathname=new URL(req.url,'http://localhost').pathname;
 const file=resolve(dir,'.'+(pathname==='/'?'/index.html':pathname));
 if(!file.startsWith(dir+sep)){res.writeHead(403);res.end();return;}
 const body=await readFile(file),type={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json'}[extname(file)]||'application/octet-stream';
 res.writeHead(200,{'Content-Type':type});res.end(body);
 }catch{res.writeHead(404);res.end();}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const browser=await chromium.launch({headless:true});
try{
 const page=await browser.newPage({viewport:{width:1280,height:900}}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{Math.random=()=>0;});
 const url='http://127.0.0.1:'+server.address().port+'/';
 const state=()=>page.evaluate(()=>JSON.parse(localStorage.getItem('netlab.v1')));
 await page.goto(url+'#learning');
 await page.locator('#learning-adaptive').waitFor();
 await page.locator('[data-mode="baseline"][data-topic="0"]').click();
 assert.equal(await page.locator('#learning-hint').count(),0);
 const q=question(0,0);
 await page.locator('[name="a0"]').fill(q.answers[0]);await page.locator('[name="a1"]').fill(q.answers[1]);
 await page.locator('#learning-form button[type="submit"], #learning-form button.primary').click();
 assert.equal((await state()).learningPilot.attempts[0].mode,'baseline');
 await page.locator('[data-mode="practice"][data-topic="0"]').click();
 for(let i=0;i<3;i++)await page.locator('#learning-hint').click();
 assert(await page.locator('#learning-hint').isDisabled());
 const q1=question(0,1);await page.locator('[name="a0"]').fill(q1.answers[0]);await page.locator('[name="a1"]').fill(q1.answers[1]);
 await page.locator('#learning-form button.primary').click();
 assert((await state()).learningPilot.attempts[1].hint);
 assert.match(await page.locator('#learning-question h2').textContent(),/ヒント付き正答/);
 await page.locator('[data-mode="post"][data-topic="0"]').click();
 const q2=question(0,2);await page.locator('[name="a0"]').fill(q2.answers[0]);await page.locator('[name="a1"]').fill(q2.answers[1]);await page.locator('#learning-form button.primary').click();
 assert.equal((await state()).learningPilot.attempts.length,3);
 await page.locator('[data-build="2"]').click();
 await page.locator('#learning-build textarea').fill(buildSolution(buildQuestion(2,0)));
 await page.locator('#learning-build form button.primary').click();
 assert.match(await page.locator('#build-work h3').textContent(),/自力正答/);
 await page.locator('#compound-start').click();
 const cq=scenario(0);
 for(const k of cq.pair){await page.locator('[data-observe="'+k+'"]').click();await page.locator('[data-cause="'+k+'"]').check();const f=cq.fixes[k];await page.locator('#compound-fix [name="device"]').selectOption(f.device);await page.locator('#compound-fix [name="context"]').fill(f.context);await page.locator('#compound-fix [name="command"]').fill(f.command);await page.locator('#compound-fix button').click();}
 for(const k of ['local','remote','dhcp','management'])await page.locator('[data-retest="'+k+'"]').click();
 await page.locator('#compound-submit').click();assert.match(await page.locator('#compound-work h3').textContent(),/自力解決/);
 await page.locator('#topology-start').click();const tq=topologyQuestion(0),sol=topologySolutions(tq);
 for(const n of tq.names)await page.locator('#topology-work textarea[name="'+n+'"]').fill(sol[n]);
 await page.locator('#topology-work form button.primary').click();assert.match(await page.locator('#topology-work h3').textContent(),/自力合格/);
 const saved=await state();assert.equal(saved.learningPilot.buildAttempts.length,1);assert.equal(saved.learningPilot.compoundAttempts.length,1);assert.equal(saved.learningPilot.topologyAttempts.length,1);
 await page.reload();await page.locator('#learning-adaptive').waitFor();assert.deepEqual((await state()).learningPilot,saved.learningPilot);
 await page.locator('nav [data-page="portfolio"]').click();
 const imported=structuredClone(saved);imported.learningPilot.attempts.push({...saved.learningPilot.attempts[0],id:'browser-import-test',variant:4});
 await page.evaluate(()=>{window.originalSetItem=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new Error('quota test')};});
 await page.locator('#restore').setInputFiles({name:'test.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(imported))});
 await page.waitForFunction(()=>document.querySelector('#toast').textContent.includes('復元を中止'));
 assert.deepEqual((await state()).learningPilot,saved.learningPilot);
 await page.evaluate(()=>{Storage.prototype.setItem=window.originalSetItem;});
 await page.locator('nav [data-page="learning"]').click();await page.locator('#learning-adaptive').waitFor();
 assert.equal(await page.locator('#learning-adaptive').getByText('未計測',{exact:true}).count()>0,true);
 await page.locator('nav [data-page="portfolio"]').click();
 await page.locator('#restore').setInputFiles({name:'test.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(imported))});
 await page.waitForFunction(()=>document.querySelector('#toast').textContent.includes('記録を統合しました'));
 assert.equal((await state()).learningPilot.attempts.length,4);
 await page.locator('#restore').setInputFiles({name:'test2.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(imported))});
 await page.waitForFunction(()=>JSON.parse(localStorage.getItem('netlab.v1')).learningPilot.attempts.length===4);
 assert.deepEqual(errors,[]);
 console.log('PASS: Chromium real DOM learning flows, all four training modes, reload, quota failure and backup deduplication');
}finally{await browser.close();await new Promise(r=>server.close(r));}
