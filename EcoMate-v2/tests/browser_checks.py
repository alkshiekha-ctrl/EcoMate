"""Chromium DOM checks using source HTML with CSS/JS embedded.
Navigation is captured through CDP; fetch/storage fixtures are explicit.
This does not exercise live Flask HTTP. Run from project root.
"""
import json
import os
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlencode, urlparse, parse_qs
import sqlite3
from contextlib import closing
from playwright.sync_api import sync_playwright
from storage import initialize, add_suggestion

ROOT = Path(__file__).resolve().parents[1]
passed = 0


def check(label, condition):
    global passed
    assert condition, label
    passed += 1
    print('PASS', label, flush=True)


def load(page, name, item=None, before=''):
    query = '?' + urlencode({'item':item}) if item is not None else ''
    page.goto('about:blank' + query)
    if name == 'dashboard/index.html':
        css, js = 'dashboard/css/styles.css', 'dashboard/js/app.js'
        css_ref, js_ref = '/dashboard/css/styles.css?v=reminders-2', '/dashboard/js/app.js?v=reminders-2'
    else:
        css, js = 'style.css', 'bin-search.js'
        css_ref, js_ref = css, js
    html = (ROOT/name).read_text()
    html = html.replace('<head>', '<head><base href="https://ecomate.test/">')
    html = html.replace(f'<link rel="stylesheet" href="{css_ref}">', '<style>'+(ROOT/css).read_text()+'</style>')
    for tag in [f'<script src="{js_ref}"></script>', f'<script defer src="{js_ref}"></script>']:
        html = html.replace(tag, '')
    html = html.replace('</body>', '<script>'+before+'\n'+(ROOT/js).read_text()+'</script></body>')
    page.set_content(html)


def food_fixture(page, data, edit=None, form=False):
    page.goto('about:blank' + ('?edit='+edit if edit is not None else ''))
    markup = ('<h1>Add food</h1><form id="foodForm"><input id="foodName" required><input id="category"><input id="quantity"><input type="date" id="expiryDate"><input type="checkbox" id="reminder"><button type="submit">Save</button></form>' if form else '<div id="savedFoodList"></div><p id="expiryCount"></p>')
    page.set_content('<html><head><base href="https://ecomate.test/"></head><body>'+markup+'</body></html>')
    page.evaluate('''data => { window.fixture = {...data}; window.alert = message => {window.fixtureAlert=message;}; Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>window.fixture[k]??null,setItem:(k,v)=>{window.fixture[k]=v; console.log("FIXTURE_WRITE:"+JSON.stringify([k,v]));},removeItem:k=>{delete window.fixture[k]; console.log("FIXTURE_WRITE:"+JSON.stringify([k,null]));}}}); }''',data)
    page.add_script_tag(content=(ROOT/'script.js').read_text())


def main():
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as p:
        db = Path(temp)/'test.db'
        initialize(db)
        executable = os.environ.get('CHROMIUM_PATH')
        if not executable and Path('/usr/bin/chromium').exists(): executable='/usr/bin/chromium'
        browser = p.chromium.launch(executable_path=executable, headless=True, args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':370,'height':805})
        errors=[]; writes={}
        page.on("console",lambda message: writes.update([json.loads(message.text[len("FIXTURE_WRITE:"):])]) if message.text.startswith("FIXTURE_WRITE:") else None)
        page.on('pageerror', lambda error: errors.append(str(error)))
        cdp=page.context.new_cdp_session(page); cdp.send('Page.enable'); events=[]
        cdp.on('Page.frameRequestedNavigation',lambda event: events.append(event))
        for item in ['Plastic bottle','Food scraps','Cardboard','Glass jar']:
            load(page,'search.html'); events.clear()
            page.get_by_role('button',name=item,exact=True).click(); page.wait_for_timeout(100)
            check('popular search '+item, any(parse_qs(urlparse(e['url']).query).get('item')==[item] and urlparse(e['url']).path=='/bin_result.html' for e in events))
        load(page,'search.html'); events.clear()
        page.locator('#itemName').fill(' Pizza box '); page.locator('#binSearchForm button').click(); page.wait_for_timeout(100)
        check('typed search trims and navigates',any(parse_qs(urlparse(e['url']).query).get('item')==['Pizza box'] for e in events))
        load(page,'search.html'); events.clear(); page.locator('#itemName').fill('   '); page.locator('#binSearchForm button').click()
        check('whitespace search rejected',not events and not page.locator('#itemName').evaluate('(e)=>e.validity.valid'))
        for item, category in [('Plastic bottle','RECYCLING'),('Food scraps','FOOD WASTE'),('Cardboard','RECYCLING'),('Glass jar','GLASS RECYCLING'),('Pizza box','RECYCLING — CHECK LOCALLY'),('Banana peel','FOOD WASTE')]:
            load(page,'bin_result.html',item)
            check('five result fields '+item,page.locator('#resultItem').inner_text()==item and page.locator('#binCategory').inner_text()==category and all(page.locator('#'+f).inner_text().strip() for f in ['binInstruction','binReason','binTip']))
        load(page,'bin_result.html','  PLASTIC   BOTTLE ')
        check('case and spaces normalized',page.locator('#resultItem').inner_text()=='Plastic bottle')
        load(page,'bin_result.html','unknown thing')
        check('unknown item not guessed',page.locator('#binCategory').inner_text()=='ITEM NOT LISTED')
        load(page,'bin_result.html')
        check('missing item handled',page.locator('#resultItem').inner_text()=='No item selected')
        load(page,'bin_result.html','x'*101)
        check('overlong URL item rejected',page.locator('#resultItem').inner_text()=='No item selected')
        page.set_viewport_size({'width':320,'height':710}); load(page,'bin_result.html','x'*100)
        check('100-character unknown item fits result card',page.evaluate('document.documentElement.scrollWidth<=innerWidth') and page.locator('#resultItem').inner_text()=='x'*100)
        load(page,'bin_result.html','<img src=x onerror=alert(1)>')
        check('item rendered as literal text',page.locator('#resultItem').inner_text()=='<img src=x onerror=alert(1)>' and page.locator('#resultItem img').count()==0)
        def persist(name):
            add_suggestion(db,name)
            return {'message':'Suggestion saved.'}
        page.expose_function('fixturePersist',persist)
        fixture="""window.fetch=async (url,opts)=>{window.lastRequest={url,method:opts.method,body:JSON.parse(opts.body)}; const value=await window.fixturePersist(window.lastRequest.body.name); return {ok:true,status:201,json:async()=>value};};"""
        load(page,'bin_result.html','unknown',fixture)
        check('suggestion hidden initially',page.locator('#suggestItemForm').is_hidden())
        page.locator('#suggestItemBtn').click(); check('suggestion opens and focuses',page.locator('#suggestItemForm').is_visible() and page.locator('#suggestName').evaluate('(e)=>e===document.activeElement'))
        page.locator('#suggestName').fill('   '); page.locator('#suggestItemForm button').click(); check('blank suggestion rejected',not page.locator('#suggestName').evaluate('(e)=>e.validity.valid'))
        page.locator('#suggestName').fill('  Example item  '); page.locator('#suggestItemForm button').click(); page.wait_for_function("document.querySelector('#suggestFeedback').textContent==='Suggestion saved.'")
        with closing(sqlite3.connect(db)) as conn: rows=conn.execute('SELECT name FROM item_suggestions').fetchall()
        check('suggestion request and persisted fixture',rows==[('Example item',)] and page.evaluate('window.lastRequest')=={'url':'/api/suggestions','method':'POST','body':{'name':'Example item'}} and page.locator('#suggestName').input_value()=='')
        page.evaluate("window.fetch=async()=>({ok:false,status:500})"); page.locator('#suggestName').fill('Another'); page.locator('#suggestItemForm button').click(); page.wait_for_function("document.querySelector('#suggestFeedback').textContent.includes('Unable')")
        check('failed suggestion retains input',page.locator('#suggestName').input_value()=='Another' and page.locator('#suggestItemForm button').is_enabled())
        page.locator('#suggestItemBtn').click(); check('suggestion closes',page.locator('#suggestItemForm').is_hidden())
        for width,height in [(320,710),(370,805),(390,844),(768,960),(1440,900)]:
            page.set_viewport_size({'width':width,'height':height})
            for name in ['search.html','bin_result.html','dashboard/index.html']:
                load(page,name,'Plastic bottle' if name=='bin_result.html' else None)
                check(f'no horizontal overflow {name} {width}x{height}',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        load(page,'search.html'); check('correct navigation state',page.locator('nav a[aria-current=page]').inner_text()=='Search' and page.locator('nav a[aria-current=page]').evaluate('(e)=>getComputedStyle(e).fontWeight')=='700' and page.locator('nav a').first.get_attribute('href')=='/home')
        load(page,'dashboard/index.html'); events.clear(); page.locator('[data-destination=search]').first.click(); page.wait_for_timeout(100)
        check('dashboard search connected',any(urlparse(e['url']).path=='/search.html' for e in events))
        load(page,'dashboard/index.html'); page.locator('[data-destination=ranks]').first.click(); check('missing dashboard feature stays truthful',page.locator('#destination-dialog').is_visible() and 'not included' in page.locator('#dialog-description').inner_text())
        record={'name':'Apple','category':'Fruit','quantity':'2','expiryDate':date.today().isoformat(),'reminder':True}
        for bad in ['not-json','{}','null']:
            food_fixture(page,{'ecoFoods':bad}); check('food malformed storage protected '+bad,page.locator('#expiryCount').inner_text()=='Expiry information unavailable' and page.evaluate('window.fixture.ecoFoods')==bad)
        food_fixture(page,{'ecoFoods':json.dumps([record])}); check('food list and expiry count fixture',page.locator('#savedFoodList h3').inner_text()=='Apple' and page.locator('#expiryCount').inner_text()=='1 items expiring soon')
        writes.clear(); page.locator('#savedFoodList button').last.click(); page.wait_for_timeout(100); check('mark used fixture',json.loads(writes.get('ecoUsedFoods','[]'))==[record] and json.loads(writes.get('ecoFoods','null'))==[])
        food_fixture(page,{'ecoFoods':json.dumps([record])},'0',True); check('food edit fixture fills form',page.locator('#foodName').input_value()=='Apple' and page.locator('h1').inner_text()=='Edit food item')
        food_fixture(page,{'ecoFoods':json.dumps([record])},'9',True); page.locator('#foodName').fill('Other'); page.locator('button').click(); check('invalid edit cannot append',page.evaluate('JSON.parse(window.fixture.ecoFoods).length')==1 and bool(page.evaluate('window.fixtureAlert')))
        food_fixture(page,{'ecoFoods':json.dumps([record])},'0',True); writes.clear(); page.locator('#foodName').fill('Pear'); page.locator('button').click(); page.wait_for_timeout(100); check('food edit saves same record',len(json.loads(writes.get('ecoFoods','[]')))==1 and json.loads(writes['ecoFoods'])[0]['name']=='Pear')
        food_fixture(page,{'ecoFoods':'[]'},None,True); writes.clear(); page.locator('#foodName').fill('Apple'); page.locator('#category').fill('Fruit'); page.locator('#quantity').fill('2'); page.locator('#expiryDate').fill(record['expiryDate']); page.locator('#reminder').check(); page.locator('button').click(); page.wait_for_timeout(100); check('food add fixture',json.loads(writes.get('ecoFoods','[]'))==[record])
        check('no uncaught JavaScript errors',not errors)
        browser.close()
    print(f'{passed} browser assertions passed')

if __name__=='__main__': main()
