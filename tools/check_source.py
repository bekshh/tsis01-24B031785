"""Check the portfolio over local HTTP using lxml; no browser rendering is implied."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
from urllib.request import urlopen
from lxml import html
import csv

class LocalFiles(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

server=ThreadingHTTPServer(('127.0.0.1',0),partial(LocalFiles,directory='src'))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
rows=[]
for lang,file in [('kk','index.html'),('ru','ru.html'),('en','en.html')]:
    doc=html.fromstring(urlopen(base+file).read().decode())
    def check(ac,steps,value,expected=True):
        rows.append([f'T-{len(rows)+1:02}',ac,'local HTTP and HTML',f'{lang}: '+steps,str(expected),str(value),'PASS' if value==expected else 'FAIL','2026-12-06','tools/check_source.py',''])
    check('AC-01','Find heading in the introduction',bool(doc.xpath('//*[@id="intro"]//h1/text()')))
    check('AC-02','Find school number', '21' in doc.get_element_by_id('education').text_content())
    check('AC-03','Resolve all eight topic anchors',sum(bool(doc.xpath('//*[@id=$id]',id=a[1:])) for a in doc.xpath('//nav[@class="index"]/a/@href')),8)
    for dest in ['kk','ru','en']:
        target=doc.xpath('//a[@data-testid=$id]/@href',id='lang-'+dest)[0]
        check('AC-04','Fetch '+dest+' and inspect HTML language',html.fromstring(urlopen(base+target).read()).get('lang'),dest)
    check('AC-05','Check exact profile target',doc.xpath('//*[@id="contact"]//a/@href'),['https://github.com/bekshh'])
    check('AC-06','Find three native expandable records with descriptions',len(doc.xpath('//details[summary and p]')),3)
    check('AC-07','Find translated AI goal',any(t in doc.get_element_by_id('plans').text_content() for t in ['AI','интеллект']))
    check('AC-08','Find a substantive privacy statement',len(doc.get_element_by_id('privacy').text_content())>70)
    check('','Fetch shared stylesheet',urlopen(base+doc.xpath('//link/@href')[0]).status,200)
    check('','Verify charset declaration',doc.xpath('//meta[@charset]/@charset'),['utf-8'])
    check('','Verify viewport declaration',bool(doc.xpath('//meta[@name="viewport"]')))
server.shutdown()
with open('docs/tests.csv','w',newline='') as f:
    w=csv.writer(f);w.writerow('test_id ac_id category steps expected actual result date evidence fix'.split());w.writerows(rows)
passed=sum(r[6]=='PASS' for r in rows)
print(f'{passed}/{len(rows)} local HTTP and HTML assertions passed')
assert passed==len(rows)
