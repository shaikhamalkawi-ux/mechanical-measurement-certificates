import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parent.parent

def main():
    checks=[];errors=[];network=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None),headless=True,args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('request',lambda r: network.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((P/'index.html').read_text(encoding='utf-8'));page.locator('#mDecision').wait_for()
        def check(name,condition):
            assert condition,name;checks.append(name)
        check('Default drift OR exact certificate',page.locator('#mDecision').get_attribute('data-status')=='universal')
        check('Default exact minima 3,4,0',page.locator('#mMetrics strong').all_text_contents()==['3','4','0'])
        page.screenshot(path=str(Path.cwd()/'app_desktop.png'),full_page=True)
        with page.expect_download() as dl:page.locator('#exportMotion').click()
        result=json.loads(Path(dl.value.path()).read_text());check('JSON certificate includes exact dual',result['decision']['branches'][0]['status']=='universal' and len(result['decision']['branches'][0]['dual_multipliers'])>0)
        page.locator('#op').select_option('and');check('Edited inputs invalidate report',page.locator('#exportMotion').is_disabled());page.locator('#calcMotion').click();check('AND not universal',page.locator('#mDecision').get_attribute('data-status')=='counterexample-exists')
        page.locator('#exGap').click();check('Gap example bounds',page.locator('#mMetrics strong').all_text_contents()==['4.8','9.4','3.8'])
        page.locator('#motionFile').set_input_files(str(P/'examples'/'drift_counterexample.csv'));page.wait_for_function("document.getElementById('motionText').value.includes('3,6,0')");check('Local CSV imported',page.locator('#exportMotion').is_disabled())
        page.locator('#motionText').fill('sample,value,radius\n0,0,0\n1,,');page.locator('#calcMotion').click();check('Missing endpoint rejected',page.locator('#mDecision').get_attribute('data-status')=='error')
        page.locator('#exDrift').click();page.locator('[data-tab=work]').click();page.locator('#exWork').click();check('Open work bounds',page.locator('#wMetrics strong').all_text_contents()==['1','7','6']);page.locator('#workClosure').select_option('closed');page.locator('#calcWork').click();check('Closed work bounds',page.locator('#wMetrics strong').all_text_contents()==['-3','3','6'])
        with page.expect_download() as dl:page.locator('#exportWork').click()
        check('Work exact report export',json.loads(Path(dl.value.path()).read_text())['interval']=={'lower':'-3','upper':'3'})
        page.locator('[data-tab=ident]').click();page.locator('#exIdent').click();check('Identifiable example',page.locator('#iDecision').get_attribute('data-status')=='identified' and page.locator('#iMetrics strong').first.inner_text()=='-0.5');page.locator('#exNonIdent').click();check('Non-identifiable example',page.locator('#iDecision').get_attribute('data-status')=='counterexample')
        with page.expect_download() as dl:page.locator('#exportIdent').click()
        check('Identification report contains null work',json.loads(Path(dl.value.path()).read_text())['result']['work'] is None)
        page.set_viewport_size({'width':390,'height':844});page.locator('[data-tab=motion]').click();page.locator('#exDrift').click();page.screenshot(path=str(Path.cwd()/'app_mobile.png'),full_page=True);check('Mobile no horizontal overflow',page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'))
        check('No uncaught JS errors',not errors);check('No external HTTP requests',not network)
        browser.close()
    print(json.dumps({'mode':'HTML content rendered in Chromium (navigation blocked by local policy)','browser_assertions':len(checks),'checks':checks,'page_errors':errors,'external_http_requests':network,'pass':True},indent=2))
if __name__=='__main__':main()
