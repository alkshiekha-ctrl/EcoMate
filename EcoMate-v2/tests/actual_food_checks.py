"""Test the actual supplied food HTML and corrected JS. --live uses real Flask HTTP.
Default mode embeds source, captures attempted navigation and uses shared storage fixture.
"""
import json
import os
import sys
from pathlib import Path
from datetime import date, timedelta
from urllib.parse import urlparse, parse_qs
from contextlib import contextmanager
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]

@contextmanager
def server(live):
    if not live:
        yield 'https://ecomate.test'
        return
    import tempfile
    from threading import Thread
    from werkzeug.serving import make_server
    from main import create_app
    with tempfile.TemporaryDirectory() as temp:
        srv = make_server('127.0.0.1', 0, create_app(Path(temp)/'accounts.db'))
        thread = Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{srv.server_port}'
        finally:
            srv.shutdown(); thread.join(); srv.server_close()


def run(base, live):
    with sync_playwright() as p:
        executable = os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
        browser = p.chromium.launch(executable_path=executable, args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':370,'height':805})
        errors=[]; events=[]; store={}; count=0
        page.on('pageerror', lambda e: errors.append(str(e)))
        def console(msg):
            if msg.text.startswith('FOOD_WRITE:'):
                k,v=json.loads(msg.text[11:]); store[k]=v
        page.on('console',console)
        cdp=page.context.new_cdp_session(page); cdp.send('Page.enable')
        cdp.on('Page.frameRequestedNavigation',lambda e:events.append(e['url']))
        def check(label, ok):
            nonlocal count
            assert ok, label
            count+=1; print('PASS',label,flush=True)
        def load(path):
            if live:
                assert page.goto(base+'/'+path).status==200
            else:
                q=path.partition('?')[2]
                page.goto('about:blank'+('?' + q if q else ''))
                home = path == 'home'
                html=(ROOT/('dashboard/index.html' if home else path.partition('?')[0])).read_text()
                css = 'dashboard/css/styles.css' if home else 'style.css'
                js = 'dashboard/js/app.js' if home else 'script.js'
                css_ref = '/'+css+'?v=reminders-2' if home else css
                script_tag = '<script defer src="/'+js+'?v=reminders-2"></script>' if home else '<script src="script.js"></script>'
                html=html.replace('<head>',f'<head><base href="{base}/">').replace(f'<link rel="stylesheet" href="{css_ref}">','<style>'+(ROOT/css).read_text()+'</style>').replace(script_tag,'')
                page.set_content(html)
                page.evaluate('''data=>{window.fixture={...data};window.alert=m=>window.fixtureAlert=m;Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>window.fixture[k]??null,setItem:(k,v)=>{window.fixture[k]=v;console.log('FOOD_WRITE:'+JSON.stringify([k,v]));},removeItem:k=>delete window.fixture[k]}})}''',store)
                page.add_script_tag(content=(ROOT/js).read_text())
            events.clear()
        def click_to(locator,path):
            events.clear(); locator.click()
            if live:
                page.wait_for_url(base+'/'+path)
            else:
                page.wait_for_timeout(120)
                assert any(urlparse(u).path=='/'+path.partition('?')[0] and urlparse(u).query==path.partition('?')[2] for u in events), (path,events)
                load(path)
        def records(key='ecoFoods'):
            value=page.evaluate('(k)=>localStorage.getItem(k)',key) if live else store.get(key)
            return json.loads(value or '[]')
        def seed(data):
            if live:
                page.evaluate('v=>localStorage.setItem("ecoFoods",JSON.stringify(v))',data)
            else: store['ecoFoods']=json.dumps(data)
        today=date.today().isoformat()
        load('food_tracker.html')
        check('DOM selection: list and count',page.locator('#savedFoodList').count()==1 and page.locator('#expiryCount').inner_text()=='0 items expiring soon')
        click_to(page.get_by_role('button',name='+ Add food item'),'add_food.html')
        check('DOM selection: actual form and five fields',all(page.locator('#'+i).count()==1 for i in ['foodForm','foodName','category','quantity','expiryDate','reminder']))
        page.locator('#foodName').fill('Apple'); page.locator('#category').select_option('Fruit & Vegetables'); page.locator('#quantity').fill('2'); page.locator('#expiryDate').fill(today); page.locator('#reminder').uncheck()
        click_to(page.get_by_role('button',name='Save food item'),'food_tracker.html')
        expected={'name':'Apple','category':'Fruit & Vegetables','quantity':'2','expiryDate':today,'reminder':False}
        check('form submission and saveFoods: all five original fields',records()==[expected])
        check('getFoods and list rendering: stored record',page.locator('#savedFoodList h3').inner_text()=='Apple' and page.locator('#savedFoodList p').inner_text()==f'Expires: {today} | Quantity: 2')
        check('expiry count: today included',page.locator('#expiryCount').inner_text()=='1 items expiring soon')
        click_to(page.get_by_role('button',name='Edit',exact=True),'add_food.html?edit=0')
        check('edit initialization: all fields and labels',all(page.locator('#'+key).input_value()==value for key,value in [('foodName','Apple'),('category','Fruit & Vegetables'),('quantity','2'),('expiryDate',today)]) and not page.locator('#reminder').is_checked() and page.locator('h1').inner_text()=='Edit food item' and page.get_by_role('button',name='Save changes').count()==1)
        page.locator('#foodName').fill('Pear'); page.locator('#reminder').check()
        click_to(page.get_by_role('button',name='Save changes'),'food_tracker.html')
        expected.update(name='Pear',reminder=True)
        check('edit submission updates same record',records()==[expected] and page.locator('#savedFoodList h3').inner_text()=='Pear')
        click_to(page.get_by_role('button',name='Edit',exact=True),'add_food.html?edit=0'); page.locator('#foodName').fill('Unsaved'); click_to(page.get_by_role('button',name='Cancel'),'food_tracker.html')
        check('cancel leaves saved food unchanged',records()==[expected])
        page.get_by_role('button',name='Mark used').click()
        if live: page.wait_for_function("document.querySelector('#savedFoodList').children.length===0")
        else: page.wait_for_timeout(120); load('food_tracker.html')
        check('mark used removes active item and stores history',records()==[] and records('ecoUsedFoods')==[expected] and page.locator('#savedFoodList h3').count()==0)
        check('expiry count updated after mark used',page.locator('#expiryCount').inner_text()=='0 items expiring soon')
        seed([{**expected,'name':f'Day {d}','expiryDate':(date.today()+timedelta(days=d)).isoformat()} for d in [-1,0,1,2,3,4]])
        load('food_tracker.html')
        check('expiry boundaries: 0 through 3 days only',page.locator('#expiryCount').inner_text()=='4 items expiring soon')
        # Verify the same saved records feed the real Home Dashboard.
        seed([]); load('home')
        title=page.locator('[data-field="reminder-title"]').first
        reminder=page.locator('[data-context="reminder"]').first
        check('home empty: no fake spinach reminder',title.inner_text()=='No expiry reminders' and reminder.is_hidden())
        load('add_food.html')
        page.locator('#foodName').fill('Fish curry'); page.locator('#category').select_option('Meat & Fish'); page.locator('#expiryDate').fill(today); page.locator('#reminder').check()
        click_to(page.get_by_role('button',name='Save food item'),'food_tracker.html')
        click_to(page.get_by_role('link',name='Home',exact=True),'home')
        check('actual add food to home: Fish curry reminder',title.inner_text()=='Fish curry expires today' and reminder.is_visible())
        click_to(reminder,'food_tracker.html')
        click_to(page.get_by_role('button',name='Edit',exact=True),'add_food.html?edit=0')
        tomorrow=(date.today()+timedelta(days=1)).isoformat()
        page.locator('#expiryDate').fill(tomorrow)
        click_to(page.get_by_role('button',name='Save changes'),'food_tracker.html')
        click_to(page.get_by_role('link',name='Home',exact=True),'home')
        check('actual edit changes home reminder',title.inner_text()=='Fish curry expires tomorrow')
        click_to(reminder,'food_tracker.html')
        page.get_by_role('button',name='Mark used').click()
        if live: page.wait_for_function("document.querySelector('#savedFoodList').children.length===0")
        else: page.wait_for_timeout(120); load('food_tracker.html')
        click_to(page.get_by_role('link',name='Home',exact=True),'home')
        check('actual mark used clears home reminder',title.inner_text()=='No expiry reminders' and reminder.is_hidden())
        # Reproduce the reported issue: three real form submissions, no seeded food.
        for name, offset in [('Fish curry', 0), ('Milk', 1), ('Bread', 2)]:
            load('food_tracker.html')
            click_to(page.get_by_role('button',name='+ Add food item'),'add_food.html')
            page.locator('#foodName').fill(name)
            page.locator('#category').select_option('Other')
            page.locator('#expiryDate').fill((date.today()+timedelta(days=offset)).isoformat())
            assert page.locator('#reminder').is_checked()
            click_to(page.get_by_role('button',name='Save food item'),'food_tracker.html')
        check('three actual submissions saved all records', [f['name'] for f in records()]==['Fish curry','Milk','Bread'])
        click_to(page.get_by_role('link',name='Home',exact=True),'home')
        check('three actual submissions display all three Home cards',page.locator('#expiry-list h3').all_inner_texts()==['Fish curry expires today','Milk expires tomorrow','Bread expires in 2 days'])
        check('three actual submissions show scroll instruction and overflow',page.locator('#expiry-list-status').inner_text()=='3 expiry reminders · Scroll to see all' and page.locator('#expiry-list').evaluate('e=>e.scrollHeight>e.clientHeight'))
        page.locator('#expiry-list').evaluate('e=>e.scrollTop=e.scrollHeight')
        check('third actual item reachable by scrolling',page.locator('#expiry-list').evaluate('e=>{const last=e.lastElementChild.getBoundingClientRect();const list=e.getBoundingClientRect();return e.scrollTop>0&&last.bottom<=list.bottom+1&&last.top>=list.top-1;}'))
        seed([{**expected,'name':f'Day {d}','expiryDate':(date.today()+timedelta(days=d)).isoformat(),'reminder':True} for d in [4,3,2,-1]]); load('home')
        check('home picks earliest eligible date',title.inner_text()=='Day 2 expires in 2 days')
        seed([{**expected,'name':'Disabled','reminder':False},{**expected,'name':'Day 3','expiryDate':(date.today()+timedelta(days=3)).isoformat(),'reminder':True}]); load('home')
        check('home respects reminder checkbox',title.inner_text()=='Day 3 expires in 3 days')
        # Multiple reminders, same-date ties, filtering and real scroll overflow.
        seed([{**expected,'name':f'Item {i}','expiryDate':(date.today()+timedelta(days=d)).isoformat(),'reminder':enabled} for i,(d,enabled) in enumerate([(3,True),(0,True),(1,True),(0,True),(2,True),(4,True),(-1,True),(0,False)])]); load('home')
        titles=page.locator('#expiry-list [data-field="reminder-title"]')
        check('home shows every eligible reminder in expiry order',titles.all_inner_texts()==['Item 1 expires today','Item 3 expires today','Item 2 expires tomorrow','Item 4 expires in 2 days','Item 0 expires in 3 days'])
        check('all reminder headings have unique IDs and linked cards',page.locator('#expiry-list').evaluate("e=>{const cards=[...e.children];const ids=cards.map(c=>c.querySelector('h3').id);return new Set(ids).size===ids.length&&cards.every((c,i)=>c.getAttribute('aria-labelledby')===ids[i]);}"))
        for width in [320,370,768,1440]:
            page.set_viewport_size({'width':width,'height':805})
            check(f'home list scrolls without horizontal overflow at {width}px',page.locator('#expiry-list').evaluate("e=>e.scrollHeight>e.clientHeight&&getComputedStyle(e).overflowY==='auto'&&document.documentElement.scrollWidth<=innerWidth"))
        page.set_viewport_size({'width':370,'height':805})
        page.locator('#expiry-list').evaluate('e=>e.scrollTop=e.scrollHeight')
        check('last reminder reachable by scrolling',page.locator('#expiry-list').evaluate('e=>e.scrollTop>0&&Math.abs(e.scrollHeight-e.clientHeight-e.scrollTop)<=1'))
        page.evaluate("window.dispatchEvent(new Event('focus'))")
        check('focus refresh preserves scroll and does not duplicate cards',titles.count()==5 and page.locator('#expiry-list').evaluate('e=>e.scrollTop>0'))
        click_to(page.locator('#expiry-list [data-context="reminder"]').last,'food_tracker.html')
        check('last reminder Check item opens existing food tracker',page.locator('#savedFoodList h3').count()==8)
        seed([expected]); load('home')
        check('single reminder does not require scrolling',page.locator('#expiry-list').evaluate('e=>e.children.length===1&&e.scrollHeight<=e.clientHeight'))

        seed([{**expected,'reminder':False},{**expected,'expiryDate':(date.today()+timedelta(days=4)).isoformat()},{**expected,'expiryDate':(date.today()-timedelta(days=1)).isoformat()}]); load('home')
        check('home excludes disabled, expired and distant dates',title.inner_text()=='No expiry reminders')
        seed([{**expected,'name':'<img src=x onerror=alert(1)>'}]); load('home')
        check('home renders food name as literal text',title.inner_text()=='<img src=x onerror=alert(1)> expires today' and title.locator('img').count()==0)
        seed([{**expected,'name':'X'*200}]); load('home')
        check('home long food name wraps',page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
        if live: page.evaluate("localStorage.setItem('ecoFoods','not-json')")
        else: store['ecoFoods']='not-json'
        load('home')
        check('home malformed data handled',title.inner_text()=='Expiry information unavailable' and reminder.is_hidden())
        check('no uncaught JS errors',not errors)
        print(f'{count} actual-food-page assertions passed ({"live Flask HTTP and browser localStorage" if live else "embedded HTML, captured navigation, storage fixture"}).')
        browser.close()

if __name__=='__main__':
    live='--live' in sys.argv
    with server(live) as base: run(base,live)
