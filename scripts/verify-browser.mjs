import assert from 'node:assert/strict';
import { chromium } from 'playwright';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { resolve,extname,sep } from 'node:path';
import { question } from '../dist/learning-model.js';
import { buildQuestion,buildSolution } from '../dist/learning-build-model.js';
import { scenario } from '../dist/learning-compound-model.js';
import { topologyQuestion,topologySolutions } from '../dist/learning-topology-model.js';
const dir=resolve(process.env.NETLAB_DIST||'dist');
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
 assert.match(await page.locator('#learning-curriculum').innerText(),/0\/6段階/);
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
 await page.locator('[data-mode="practice"][data-topic="0"]').click();
 const q3=question(0,3);await page.locator('[name="a0"]').fill(q3.answers[0]);await page.locator('[name="a1"]').fill(q3.answers[1]);await page.locator('#learning-form button.primary').click();
 assert.equal((await state()).learningPilot.attempts.length,4);assert(!(await state()).learningPilot.attempts.some(a=>a.id==='browser-import-test'));
 await page.locator('nav [data-page="portfolio"]').click();
 await page.locator('#restore').setInputFiles({name:'test.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(imported))});
 await page.waitForFunction(()=>document.querySelector('#toast').textContent.includes('記録を統合しました'));
 assert.equal((await state()).learningPilot.attempts.length,5);
 await page.locator('#restore').setInputFiles({name:'test2.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(imported))});
 await page.waitForFunction(()=>JSON.parse(localStorage.getItem('netlab.v1')).learningPilot.attempts.length===5);
 const beforeInvalid=await state();const conflict=structuredClone(imported);conflict.learningPilot.attempts[0].answers=['bad','bad'];
 await page.locator('#restore').setInputFiles({name:'conflict.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(conflict))});await page.waitForFunction(()=>document.querySelector('#toast').textContent.includes('正しいNETLAB'));assert.deepEqual(await state(),beforeInvalid);
 const hostile=structuredClone(beforeInvalid);hostile.records.push({id:'x" onclick="window.injected=1',labId:'INC-01',title:'test',cat:'OSPF',mode:'模擬演習',finished:new Date().toISOString(),passed:true,seconds:1,hints:0,commands:[],checks:[]});await page.locator('#toast').evaluate(e=>e.textContent='');await page.locator('#restore').setInputFiles({name:'hostile.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(hostile))});await page.waitForFunction(()=>document.querySelector('#toast').textContent.includes('正しいNETLAB'));assert.deepEqual(await state(),beforeInvalid);assert.equal(await page.evaluate(()=>window.injected),undefined);
 await page.setViewportSize({width:393,height:852});await page.locator('nav [data-page="learning"]').click();await page.locator('#learning-adaptive').waitFor();assert(await page.locator('#adaptive-start').isVisible());
 const mobile=await browser.newPage({viewport:{width:393,height:852},isMobile:true,hasTouch:true,deviceScaleFactor:2});const mobileErrors=[];mobile.on('pageerror',e=>mobileErrors.push(e.message));await mobile.addInitScript(()=>{Math.random=()=>0;});
 await mobile.goto(url+'#learning');await mobile.locator('#learning-adaptive').waitFor();
 const noOverflow=async()=>assert(await mobile.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'page-level horizontal overflow');
 await noOverflow();
 await mobile.locator('[data-build="2"]').tap();const editor=mobile.locator('#learning-build textarea');assert.equal(await editor.getAttribute('autocapitalize'),'off');assert.equal(await editor.evaluate(e=>parseFloat(getComputedStyle(e).fontSize)),16);
 assert((await mobile.locator('#learning-build form button.primary').boundingBox()).height>=44);
 await editor.fill(buildSolution(buildQuestion(2,0)));await mobile.locator('#learning-build form button.primary').tap();assert.match(await mobile.locator('#build-work h3').textContent(),/自力正答/);await noOverflow();
 await mobile.setViewportSize({width:320,height:740});await noOverflow();
 await mobile.locator('nav [data-page="practice"]').tap();await mobile.locator('#practice-root').waitFor();await noOverflow();
 await mobile.locator('nav [data-page="aws"]').tap();await mobile.locator('#aws-root').waitFor();await noOverflow();
 assert.deepEqual(mobileErrors,[]);await mobile.close();
 for(const name of ['home','practice','aws','labs','learning','assessment','diagnostics','history','portfolio']){
 await page.locator('nav [data-page="'+name+'"]').click();
 await page.waitForFunction(n=>document.querySelector('nav [data-page="'+n+'"]').classList.contains('active'),name);
 assert((await page.locator('#app').innerText()).trim().length>20,'empty page '+name);
 }

 // Quantitative incident checkpoints: actual DOM controls + localStorage persistence.
 await page.setViewportSize({width:1280,height:900});
 await page.locator('nav [data-page="labs"]').click();
 await page.locator('[data-start="INC-01"]').click();
 const incident=JSON.parse(await readFile(resolve(dir,'scenarios.json'),'utf8')).find(x=>x.id==='INC-01');
 await page.locator('#cmd').fill(incident.cmd);await page.locator('#cmd').press('Enter');
 await page.locator('[data-field="cause"]').fill(incident.cause);
 await page.locator('#markcause').click();assert(await page.locator('#markcause').isDisabled());
 await page.locator('[data-field="config"]').fill(incident.fix);await page.locator('#applyconfig').click();
 await page.locator('[data-cmd="test connectivity"]').click();
 let draft=(await state()).drafts['INC-01'];assert(draft.diagnosis.matched);assert(draft.commands.some(c=>c.restored&&c.output.includes('PASS')));
 await page.locator('nav [data-page="practice"]').click();
 await page.locator('#timer').click();await page.locator('[data-field="cause"]').fill('observed cause');await page.locator('#mark-diagnosis').click();
 assert(await page.locator('#mark-diagnosis').isDisabled());assert.equal((await state()).practiceDrafts['1'].phaseTimes.source,'self-reported-PT');
 await page.locator('nav [data-page="aws"]').click();await page.locator('#aws-nav [data-page="模擬障害試験"]').click();
 await page.locator('#blind-start').click();await page.locator('#blind-observe').click();
 const causes=await page.locator('#blind-cause option').allTextContents();
 await page.locator('#blind-cause').selectOption(String(causes.indexOf('予約済み同時実行数の上限')));await page.locator('#blind-diagnose').click();
 const fixes=await page.locator('#blind-fix option').allTextContents();
 await page.locator('#blind-fix').selectOption(String(fixes.indexOf('負荷を抑え、承認済み上限に戻す')));await page.locator('#blind-repair').click();await page.locator('#blind-check').click();await page.locator('#blind-submit').click();
 const awsSaved=(await state()).aws.attempts.at(-1);assert(awsSaved.pass);assert.equal(awsSaved.blind.source,'simulation');assert.equal((await state()).records.find(r=>r.aws?.blind).mode,'AWS模擬障害（自動採点）');
 await page.reload();await page.locator('#aws-root').waitFor();assert.deepEqual((await state()).aws.attempts.at(-1),awsSaved);
 assert.deepEqual(errors,[]);
 console.log('PASS: Chromium real DOM learning flows, all four training modes, reload, quota failure and backup deduplication');
}finally{await browser.close();await new Promise(r=>server.close(r));}

