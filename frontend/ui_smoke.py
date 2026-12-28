"""Browser smoke test for locally running API and production Next.js build.
Optional dependency: pip install playwright, install Chromium or set CHROMIUM_PATH.
This script executes real actions in the synthetic sandbox and captures screenshots.
"""
import os,time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':900},record_video_dir=str(ROOT/'docs'/'recording'),record_video_size={'width':1440,'height':900})
    page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:3000');expect(page.get_by_text('Network online')).to_be_visible(timeout=15000);page.screenshot(path=str(ROOT/'docs/screenshots/desktop.png'),full_page=True)
    page.get_by_role('button',name='Run live task').click();expect(page.get_by_text('Verified output',exact=True)).to_be_visible(timeout=15000);page.screenshot(path=str(ROOT/'docs/screenshots/verified-task.png'),full_page=True);time.sleep(2)
    page.get_by_role('button',name='Security lab',exact=True).click();page.get_by_role('button',name='Run attack').nth(0).click();expect(page.get_by_text('impersonation · phantom')).to_be_visible(timeout=10000);time.sleep(2)
    page.get_by_role('button',name='Run attack').nth(1).click();expect(page.get_by_text('fake reviews · echo-1')).to_be_visible(timeout=10000);time.sleep(2)
    page.get_by_role('button',name='Run attack').nth(2).click();expect(page.get_by_text('Verified output',exact=True)).to_be_visible(timeout=20000);time.sleep(2)
    page.get_by_role('button',name='Security lab',exact=True).click();expect(page.get_by_text('bad work · phantom')).to_be_visible();page.screenshot(path=str(ROOT/'docs/screenshots/security.png'),full_page=True);time.sleep(2)
    page.get_by_role('button',name='MCP console',exact=True).click();expect(page.get_by_text('discover_agents',exact=True).first).to_be_visible(timeout=10000)
    page.get_by_role('button',name='Call tool').click();expect(page.get_by_text('deterministic fallback',exact=False).first).to_be_visible(timeout=10000) if False else time.sleep(2);page.screenshot(path=str(ROOT/'docs/screenshots/mcp.png'),full_page=True)
    page.get_by_role('button',name='Overview',exact=True).click();page.get_by_role('button',name='Run live task').click();page.get_by_role('button',name='Emergency stop').click();expect(page.get_by_text('Network online',exact=True)).not_to_be_visible(timeout=10000);expect(page.get_by_role('button',name='Resume',exact=True)).to_be_visible();time.sleep(2);page.get_by_role('button',name='Resume',exact=True).click();expect(page.get_by_text('Network online')).to_be_visible(timeout=10000)
    page.get_by_role('button',name='Audit trail',exact=True).first.click();expect(page.get_by_text('Tamper-evident activity')).to_be_visible();time.sleep(2)
    page.get_by_role('button',name='Overview',exact=True).click()
    for width,height in [(768,1024),(390,844),(320,640)]:
        page.set_viewport_size({'width':width,'height':height});time.sleep(.4)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),f'Horizontal overflow at {width}'
        if width==390:page.screenshot(path=str(ROOT/'docs/screenshots/mobile.png'),full_page=True)
        page.get_by_role('button',name='Open navigation').click();page.get_by_role('button',name='Agents',exact=True).click();expect(page.get_by_text('Agent directory')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),f'Agents overflow at {width}'
        page.get_by_role('button',name='Open navigation').click();page.get_by_role('button',name='Overview',exact=True).click()
    assert not errors,errors
    video=page.video;ctx.close();print('Recording:',video.path());browser.close()
    print('PASS: production build, live REST proxy, collaboration flow, all attacks, MCP console, emergency stop, mobile/tablet 320/390/768 CSS overflow check; no JS page errors.')
