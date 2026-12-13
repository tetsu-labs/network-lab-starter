import assert from 'node:assert/strict';
import {chromium} from 'playwright';

const browser=await chromium.launch({headless:true});
try {
  const page=await browser.newPage({acceptDownloads:true});
  const legacy={records:[{labId:'INC-01',timestamp:'2026-12-13T10:00:00Z',passed:true}],drafts:{},exam:null};
  await page.addInitScript(data => localStorage.setItem('netlab.v1',JSON.stringify(data)), legacy);
  page.on('pageerror', e=>console.error('BROWSER PAGE ERROR:',e.message));
  page.on('console', m=>{if(m.type()==='error')console.error('BROWSER CONSOLE:',m.text());});
  await page.goto('http://127.0.0.1:8000/',{waitUntil:'domcontentloaded'});
  await page.locator('#evidence-bridge-status').waitFor();
  const original=await page.evaluate(()=>JSON.parse(localStorage.getItem('netlab.v1')).records);
  await page.locator('#evidence-import').setInputFiles('cross-python.json');
  await page.waitForFunction(()=>document.querySelector('#evidence-bridge-status')?.textContent?.includes('1件'));
  const detail=page.locator('#evidence-bridge-list details');
  assert.equal(await detail.count(),1);
  assert.match(await detail.first().textContent(),/DNS 接続確認/);
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('netlab.v1')).records),original,'original training records must not change');
  await page.locator('#evidence-import').setInputFiles('cross-python.json');
  await page.waitForFunction(()=>document.querySelector('#evidence-bridge-status')?.textContent?.includes('1件'));
  assert.equal(await detail.count(),1,'duplicate import must be idempotent');
  const downloadPromise=page.waitForEvent('download');
  await page.locator('#evidence-export').click();
  const download=await downloadPromise;
  const fs=await import('node:fs/promises');
  const netlab=JSON.parse(await fs.readFile(await download.path(),'utf8'));
  assert.equal(netlab.schema,'tetsu.evidence.v1');
  assert.equal(netlab.records[0].verification,'SIMULATED');
  assert.deepEqual(await page.evaluate(()=>JSON.parse(localStorage.getItem('netlab.v1')).records),original);
  console.log('Browser evidence import/export and legacy preservation: PASS');
} finally { await browser.close(); }
