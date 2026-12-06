"""Browser regression for V1.1, independent of live Pages hosting."""
import json, os, csv, io
from pathlib import Path
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parent.parent

def main():
    checks=[];errors=[];network=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None),headless=True,args=['--no-sandbox'])
        page=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:network.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.set_content((P/'index.html').read_text(encoding='utf-8'))
        def check(n,c):
            assert c,n;checks.append(n)
        def get_report(id):
            with page.expect_download() as dl:page.locator('#'+id).click()
            return json.loads(Path(dl.value.path()).read_text())
        def get_csv(id):
            with page.expect_download() as dl:page.locator('#'+id).click()
            return list(csv.reader(io.StringIO(Path(dl.value.path()).read_text())))
        check('V1.1 header', '1.1.0' in page.locator('header').inner_text())
        check('Default proof unchanged',page.locator('#mDecision').get_attribute('data-status')=='universal')
        m=get_report('exportMotion');check('Motion report exact values and v1.1 version',m['version']=='1.1.0' and m['sharp_minima']['R']=='3' and m['sharp_minima']['T']=='4' and m['sharp_minima']['E']=='0')
        check('Coverage 4/4',m['diagnostics']['coverage']['retained_fraction']=='1')
        check('Individual threshold margin negative while OR universally true',m['diagnostics']['metrics'][0]['margin']=='-1/2' and m['decision']['status']=='universal')
        page.locator('summary').filter(has_text='Uncertainty sensitivity').click();page.locator('#runSweep').click();m=get_report('exportMotion')
        check('Sensitivity six scenarios',len(m['sensitivity'])==6 and m['sensitivity'][3]['R']=='3' and m['sensitivity'][0]['R']=='6')
        check('Sensitivity graph present',page.locator('#motionSweepOut svg').count()==1)
        check('Motion summary CSV exact threshold',any(row[:5]==['R','6','3','7/2','-1/2'] for row in get_csv('summarymotion')))
        page.locator('#editmotion').click();check('Table editor opens default rows',page.locator('#editRowsmotion tbody tr').count()==4)
        page.locator('#editRowsmotion tbody tr').last.locator('input').nth(1).fill('7');page.locator('#applymotion').click();check('Table edit writes CSV and invalidates certificate',page.locator('#motionText').input_value().endswith('3,7,0') and page.locator('#exportMotion').is_disabled())
        page.locator('#calcMotion').click();check('Edited table calculated',get_report('exportMotion')['sharp_minima']['R']=='4')
        page.locator('#exDrift').click();
        page.locator('#exGap').click();m=get_report('exportMotion');check('Gap coverage exact',m['diagnostics']['coverage']['missing']==2 and m['diagnostics']['coverage']['longest_gap']==1 and m['diagnostics']['coverage']['retained_fraction']=='5/7')
        page.locator('#tR').fill('8');check('Motion outputs cleared on edit',page.locator('#mMetrics').inner_text()=='' and page.locator('#motionExtra').is_hidden() and page.locator('#summarymotion').is_disabled())
        page.locator('#calcMotion').click();check('Motion new result after Calculate',not page.locator('#summarymotion').is_disabled());page.locator('#exDrift').click()
        page.locator('summary').filter(has_text='Uncertainty sensitivity').evaluate("e=>e.parentElement.open=false")
        page.screenshot(path=str(P/'app_v11_motion.png'),full_page=True)
        page.locator('[data-tab=work]').click();page.locator('#exLoop').click();w=get_report('exportWork')
        check('New closed synthetic loop',w['interval']=={'lower':'-6','upper':'-2'} and w['closed'])
        check('Exact endpoint witness work',w['witnesses']['lower']['total']=='-6' and w['witnesses']['upper']['total']=='-2' and w['witnesses']['verified'])
        check('Midpoint-box work and strict sign',w['witnesses']['midpoint']['total']=='-4' and w['witnesses']['sign']=='Strictly negative' and not w['witnesses']['zero_attainable'])
        check('Force-displacement plot',page.locator('#workPlot svg').count()==1)
        page.locator('summary').filter(has_text='Work accumulation').click();check('Cumulative chart',page.locator('#workCumulative svg').is_visible())
        c=get_csv('exportWitness');check('Witness CSV all samples and edges',len(c)==13 and c[1][0]=='0' and c[5][0]=='4' and c[-1][0]=='5')
        check('Summary work CSV',any(row==['Lower','-6'] for row in get_csv('summarywork')))
        page.screenshot(path=str(P/'app_v11_work.png'),full_page=True)
        page.locator('#workText').fill('sample,x_low,x_high,f_low,f_high\n\n10,0,0,2,2\n11,1,1,2,2');check('Work results invalidated',page.locator('#workExtra').is_hidden() and page.locator('#exportWitness').is_disabled() and page.locator('#wMetrics').inner_text()=='')
        page.locator('#workClosure').select_option('open');page.locator('#calcWork').click();c=get_csv('exportWitness');check('Blank rows and offset native indices preserved',c[1][0]=='10' and c[2][0]=='11')
        page.locator('[data-tab=ident]').click();page.locator('#exIdent').click();r=get_report('exportIdent');check('Identifiable example unchanged',r['result']['work']=='-1/2' and r['affine']['work_change']=='0')
        page.locator('#exNonIdent').click();r=get_report('exportIdent');check('Nonidentifiable affine witness',r['result']['work'] is None and r['affine']['work_change']=='1')
        check('Ident summary CSV',any(row==['1','1'] for row in get_csv('summaryident')))
        page.locator('#identText').fill('sample,x,force\n0,0,2\n1,,\n2,0,3');page.locator('#calcIdent').click();check('Invalid input clears ident export',page.locator('#iDecision').get_attribute('data-status')=='error' and page.locator('#summaryident').is_disabled())
        page.locator('#exIdent').click()
        for tab in ['motion','work','ident']:
            page.set_viewport_size({'width':390,'height':844});page.locator('[data-tab='+tab+']').click()
            check('Mobile width '+tab,page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'))
        page.locator('[data-tab=motion]').click();page.locator('#exDrift').click();page.screenshot(path=str(P/'app_v11_mobile.png'),full_page=True)
        page.emulate_media(media='print');check('Print hides input panel',page.locator('#motion .split>article').first.is_hidden() and page.locator('#mDecision').is_visible());page.emulate_media(media='screen')
        check('No page errors',not errors);check('No external HTTP requests',not network);b.close()
    print(json.dumps({'browser_assertions':len(checks),'checks':checks,'page_errors':errors,'external_http_requests':network,'pass':True,'scope':'Actual Chromium set_content execution; not a live Pages availability test.'},indent=2))
if __name__=='__main__':main()
