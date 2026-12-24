"""Extended regression for the deployed IT QUEST HTML. Synthetic data only."""
import os
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from browser_live_test import exercise

HTML = Path(__file__).with_name("IT_QUEST_v2.6.6.html")

def extended(browser, url=None):
    ctx = browser.new_context(viewport={"width":390,"height":844}, offline=url is None, has_touch=True, is_mobile=True)
    if url is not None:
        ctx.route("**/*", lambda route: route.continue_() if route.request.url == url else route.abort())
    p = ctx.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    try:
        p.goto(url or HTML.as_uri(), wait_until="load")
        p.locator("#mobilePage").select_option("review")
        result = p.evaluate("""() => {
            if(uBank.length!==424||uIds.size!==424) throw Error('bank count');
            uStart('mix',424);
            let totals={right:0,wrong:0};
            for(let i=0;i<424;i++){
              const q=uQueue[uPos], opts=[...document.querySelectorAll('#uOptions button')];
              if(opts.length!==4||new Set(opts.map(b=>b.textContent)).size!==4||opts.filter(b=>b.textContent===q.a).length!==1||!q.e) throw Error('invalid item '+q.id);
              const correct=i%2===0;
              opts.find(b=>(b.textContent===q.a)===correct).click();
              if(!document.querySelector('#uFeedback').textContent.startsWith(correct?'正解：':'正解は：')) throw Error('grading '+q.id);
              totals[correct?'right':'wrong']++;
              if(!opts.every(b=>b.disabled)) throw Error('double answer guard '+q.id);
              document.querySelector('#uNext').click();
            }
            if(document.querySelector('#uScore').textContent!=='212/424 正解') throw Error('total mismatch');
            return totals;
        }""")
        assert result=={"right":212,"wrong":212},result
        print("PASS: 424 unique questions, 212 correct + 212 incorrect, option validation and grade", flush=True)
        p.locator("#mobilePage").select_option("practice")
        roles=p.locator("#practicePanel").get_by_role
        for title in p.evaluate("practiceBank.map(c=>c.title)"):
            roles("button",name=title,exact=True).click()
            roles("button",name="ヒント",exact=True).click()
            roles("button",name="手順と期待結果を見る",exact=True).click()
            roles("button",name="実機で確認できた",exact=True).click()
            roles("button",name="課題一覧へ",exact=True).click()
        assert p.evaluate("Object.keys(practiceRecords()).length") == 12
        print("PASS: all 12 practice records (simulated self-report, not physical tasks)", flush=True)
        p.locator("#mobilePage").select_option("1")
        git=p.frame_locator("#f1")
        expect(git.locator("#missions button")).to_have_count(30)
        gf=p.locator("#f1").element_handle().content_frame()
        # The app's built-in solutions are driven through its simulated form,
        # never by executing host Git commands.
        result=gf.evaluate("""() => {
           const out=[];
           for(let i=0;i<levels.length;i++){
             start(i);
             for(const cmd of levels[i].h){
               document.querySelector('#cmd').value=cmd;
               document.querySelector('#cmd').form.dispatchEvent(new Event('submit',{cancelable:true}));
             }
             out.push({id:i+1,passed:cleared,missing:levels[i].goals.filter(g=>!g[1]()).map(g=>g[0])});
           }
           return out;
        }""")
        failed=[x for x in result if not x["passed"]]
        print("Git missions:",len(result)-len(failed),"/",len(result),"failures",failed,flush=True)
        p.locator("#mobilePage").select_option("0")
        infra=p.frame_locator("#f0")
        expect(infra.locator("#legacy")).to_be_visible()
        infra.locator("#legacy").click()
        f=p.locator("#f0").element_handle().content_frame()
        r=f.evaluate("""() => {
            let base=[];for(let i=0;i<missions.length;i++){
               const t=fresh(i);execute(t,missions[i][2]);base.push({id:i+1,pass:!!missions[i][3](t)});
            }
            return {base,internal:window.testResults||[]};
        }""")
        bf=[x for x in r["base"] if not x["pass"]]
        af=[x for x in r["internal"] if not x[1]]
        print("Shell baseline:",len(r["base"])-len(bf),"/",len(r["base"]),"failures",bf,flush=True)
        print("Shell internal:",len(r["internal"])-len(af),"/",len(r["internal"]),"failures",af,flush=True)
        assert len(r["base"])==30 and r["internal"],r
        assert not failed and not bf and not af and not errors, (failed,bf,af,errors)
    finally:
        ctx.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        engine=os.environ.get("BROWSER","chromium")
        browser=getattr(pw,engine).launch()
        # WebKit cannot load file:// when Playwright sets offline=True.
        # Serve only the package locally and block all external requests.
        server=None
        url=None
        if engine=="webkit":
            server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(HTML.parent)))
            Thread(target=server.serve_forever,daemon=True).start()
            url=f"http://127.0.0.1:{server.server_port}/{HTML.name}"
        try:
            for vp in ({"width":1280,"height":900},{"width":390,"height":844}):
                exercise(browser,vp,url)
            extended(browser,url)
        finally:
            browser.close()
            if server is not None:
                server.shutdown()
                server.server_close()
