"""Run from repository root with Python, Playwright, and Chromium installed."""
import csv
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory='src'))
Thread(target=server.serve_forever, daemon=True).start()
origin = f'http://127.0.0.1:{server.server_port}'
rows = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page()
    for lang, file in [('kk','index.html'),('ru','ru.html'),('en','en.html')]:
        errors = []
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.goto(f'{origin}/{file}')
        def record(ac, category, steps, expected, actual):
            rows.append([f'T-{len(rows)+1:02}',ac,category,f'{lang}: {steps}',expected,str(actual),
                         'PASS' if str(actual)==str(expected) else 'FAIL','2026-12-06','tools/check.py',''])
        record('AC-01','content','Inspect visible introduction',True,page.locator('h1').is_visible())
        record('AC-02','content','Check school number and degree in education',True,'21' in page.locator('#education').inner_text() and page.locator('#education h3').count()==2)
        record('AC-03','navigation','Resolve all index links',8,page.locator('.index a').evaluate_all("(links)=>links.filter(a=>document.querySelector(a.hash)).length"))
        for dest in ['en','kk','ru']:
            page.get_by_test_id('lang-'+dest).click()
            record('AC-04','language','Switch to '+dest,dest,page.locator('html').get_attribute('lang'))
        page.goto(f'{origin}/{file}')
        record('AC-05','contact','Inspect contact target','https://github.com/bekshh',page.locator('#contact a').get_attribute('href'))
        page.locator('summary').first.focus()
        page.keyboard.press('Enter')
        record('AC-06','keyboard','Open first entity with Enter',True,page.locator('details').first.locator('p').is_visible())
        record('AC-07','content','Read career section heading',True,page.locator('#plans h3').is_visible())
        record('AC-08','privacy','Read privacy paragraph',True,page.locator('#privacy p').is_visible())
        for width in [375,1280]:
            page.set_viewport_size({'width':width,'height':850})
            record('','layout',f'Check horizontal overflow at {width}px',False,page.evaluate('document.documentElement.scrollWidth>innerWidth'))
            if lang=='ru':
                page.screenshot(path=f'docs/evidence/local-ru-{width}.png',full_page=True)
        record('','runtime','Count browser errors',0,len(errors))
    browser.close()
server.shutdown()
with open('docs/tests.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow('test_id ac_id category steps expected actual result date evidence fix'.split());w.writerows(rows)
passed=sum(r[6]=='PASS' for r in rows)
print(f'{passed}/{len(rows)} local checks passed')
assert passed==len(rows)
