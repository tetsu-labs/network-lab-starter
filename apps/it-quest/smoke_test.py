from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 p=b.new_page(viewport={'width':390,'height':844}); errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_content((Path(__file__).resolve().parent/'IT_QUEST_v2.6.6.html').read_text());p.wait_for_timeout(300)
 print('title',p.title()); print(p.evaluate('({bank:uBank.length,unique:uIds.size,inc:incBank.length,practice:practiceBank.length})'))
 for x in ['review','0','1','2','incident','practice','home']:
  p.evaluate('(x)=>openPage(x)',x); p.wait_for_timeout(200);print('opened',x)
 print('errors',errors);assert not errors
 print('daily',p.evaluate('localDay(new Date(2026,11,13))'));assert p.evaluate('uShuffle([1,2,3]).sort().join()')=='1,2,3'
