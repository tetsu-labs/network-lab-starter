"""Real Chromium regression. Uses disposable browser profiles and synthetic progress."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

HTML = Path(__file__).resolve().with_name("IT_QUEST_v2.6.6.html")

def exercise(browser, viewport, url=None):
    context = browser.new_context(viewport=viewport, offline=url is None, accept_downloads=True)
    if url is not None:
        context.route("**/*", lambda route: route.continue_() if route.request.url == url else route.abort())
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())
    def nav(key):
        if viewport["width"] <= 600:
            page.locator("#mobilePage").select_option(key)
        else:
            page.locator(f"header button[data-page='{key}']").click()
    def button(panel, label):
        page.locator(panel).get_by_role("button", name=label, exact=True).click()
    try:
        page.goto(url or HTML.as_uri(), wait_until="load")
        expect(page.locator("#home")).to_be_visible()
        assert page.evaluate("uBank.length === 424 && uIds.size === 424 && incBank.length === 12 && practiceBank.length === 12")
        for key in ("0", "1", "2"):
            nav(key)
            expect(page.locator("#f"+key)).to_be_visible()
            expect(page.frame_locator("#f"+key).locator("body")).not_to_be_empty()
        nav("review")
        page.locator("#uThree").click()
        for _ in range(3):
            answer = page.evaluate("uQueue[uPos].a")
            button("#uOptions", answer)
            expect(page.locator("#uFeedback")).to_contain_text("正解：")
            page.locator("#uNext").click()
        expect(page.locator("#uScore")).to_have_text("3/3 正解")
        nav("incident")
        for case in page.evaluate("incBank"):
            button("#incPanel", case["title"])
            for i in case["req"]:
                button("#incPanel", case["obs"][i][0])
            button("#incPanel", "原因を特定する")
            for phase in ("cause", "fix", "verify"):
                button("#incPanel", case[phase])
            expect(page.locator("#incPanel")).to_contain_text("自力解決：合格")
            button("#incPanel", "シナリオ一覧に戻る")
        assert page.evaluate("Object.keys(incRecords()).length") == 12
        nav("practice")
        button("#practicePanel", "次の未達成課題")
        button("#practicePanel", "ヒント")
        button("#practicePanel", "手順と期待結果を見る")
        button("#practicePanel", "実機で確認できた")
        assert page.evaluate("Object.keys(practiceRecords()).length") == 1
        nav("home")
        with TemporaryDirectory() as temp:
            backup = Path(temp)/"progress.json"
            with page.expect_download() as download:
                page.locator("#export").click()
            download.value.save_as(backup)
            saved = json.loads(backup.read_text())
            assert saved["format"] == "IT-QUEST-1"
            assert len(json.loads(saved["records"]["itquest-incidents-v1"])) == 12
            page.reload()
            assert page.evaluate("Object.keys(incRecords()).length") == 12
            page.evaluate("localStorage.clear()")
            page.reload()
            assert page.evaluate("Object.keys(incRecords()).length") == 0
            page.locator("#file").set_input_files(backup)
            expect(page.locator("#msg")).to_contain_text("復元しました")
            assert page.evaluate("Object.keys(incRecords()).length") == 12
            assert page.evaluate("Object.keys(practiceRecords()).length") == 1
            invalid = Path(temp)/"bad.json"
            invalid.write_text('{"format":"invalid","records":{}}')
            page.locator("#file").set_input_files(invalid)
            expect(page.locator("#msg")).to_contain_text("復元失敗")
            assert page.evaluate("Object.keys(incRecords()).length") == 12
        assert not errors, errors
        print(f"PASS {viewport}: tabs, quiz, 12 incidents, practice record, reload, export/import, invalid backup")
    finally:
        context.close()

if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            for viewport in ({"width":1280,"height":900}, {"width":390,"height":844}):
                exercise(browser, viewport)
        finally:
            browser.close()
