"""Optional real HTTP + Chromium checks; requires Flask and Playwright."""
import os
import sqlite3
from contextlib import closing
import tempfile
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from main import create_app


def main():
    with tempfile.TemporaryDirectory() as temp:
        db = Path(temp) / 'accounts.db'
        server = make_server('127.0.0.1', 0, create_app(db))
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
        try:
            with sync_playwright() as p:
                executable = os.environ.get('CHROMIUM_PATH')
                if not executable and Path('/usr/bin/chromium').exists():
                    executable = '/usr/bin/chromium'
                browser = p.chromium.launch(executable_path=executable, headless=True, args=['--no-sandbox'])
                page = browser.new_page(viewport={'width':370,'height':805})
                errors=[]
                page.on('pageerror',lambda error: errors.append(str(error)))
                assert page.goto(base+'/home').status == 200
                page.locator('[data-destination=search]').first.click()
                page.wait_for_url('**/search.html')
                for item in ['Plastic bottle','Food scraps','Cardboard','Glass jar']:
                    page.get_by_role('button',name=item,exact=True).click()
                    page.wait_for_url('**/bin_result.html?*')
                    assert page.locator('#resultItem').inner_text()==item
                    assert page.locator('#binInstruction').inner_text().strip()
                    page.get_by_role('link',name='Search another item').click()
                    page.wait_for_url('**/search.html')
                for item in ['Pizza box','Banana peel','Unlisted item']:
                    page.locator('#itemName').fill(item)
                    page.locator('#binSearchForm button').click()
                    page.wait_for_url('**/bin_result.html?*')
                    assert page.locator('#resultItem').inner_text()==item
                    if item=='Unlisted item':
                        assert page.locator('#binCategory').inner_text()=='ITEM NOT LISTED'
                    else:
                        page.get_by_role('link',name='Search another item').click()
                        page.wait_for_url('**/search.html')
                page.locator('#suggestItemBtn').click()
                page.locator('#suggestName').fill('Unlisted item')
                page.locator('#suggestItemForm button').click()
                page.wait_for_function("document.querySelector('#suggestFeedback').textContent==='Suggestion saved.'")
                with closing(sqlite3.connect(db)) as conn:
                    assert conn.execute('SELECT name FROM item_suggestions').fetchall()==[('Unlisted item',)]
                page.get_by_role('link',name='Home').click()
                page.wait_for_url('**/home')
                assert page.title()=='EcoMate | Home'
                assert not errors, errors
                browser.close()
                print('PASS: live Flask + Chromium search, result, suggestion persistence, Home navigation')
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

if __name__ == '__main__':
    main()
