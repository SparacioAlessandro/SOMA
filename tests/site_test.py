import sys,os,threading,http.server,functools,json
from playwright.sync_api import sync_playwright
ROOT=sys.argv[1]; OUT=sys.argv[2]; os.makedirs(OUT,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT)); threading.Thread(target=srv.serve_forever,daemon=True).start()
U=f'http://127.0.0.1:{srv.server_port}/index.html'; bad=[]; ok=0
def t(name,c):
    global ok
    if c: ok+=1
    else: bad.append(name)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1280,'height':900},accept_downloads=True); g=c.new_page(); errs=[]
    g.on('pageerror',lambda e:errs.append(str(e))); c.route('**/*',lambda r:r.continue_() if '127.0.0.1' in r.request.url else r.abort())
    g.goto(U)
    for pg in ['home','how-to-use','library','matrix','results','team','build','methodology']:
        g.click(f'.nav-link[data-page="{pg}"]') if pg!='home' else None
        g.wait_for_timeout(500); t('page '+pg,g.is_visible('#page-'+pg)); g.screenshot(path=f'{OUT}/d_{pg}.jpg',type='jpeg',quality=60,full_page=True)
    t('address changes',g.url.endswith('#methodology')); g.go_back(); g.wait_for_timeout(200); t('back button',g.is_visible('#page-build'))
    g.goto(U+'#library'); g.reload(); t('direct link',g.is_visible('#page-library'))
    g.fill('#library-search','P06'); t('search by code',g.locator('#library-content [data-search]:visible').count()==2)
    g.fill('#library-search','zzzz'); t('empty search message','No module' in g.inner_text('#lib-count'))
    g.fill('#library-search','breath'); g.click('#pfilter-m >> text=Informal'); n=g.locator('#practices-grid-m [data-search]:visible').all(); t('filter keeps the search',all('breath' in x.get_attribute('data-search').lower() for x in n))
    files=set()
    for L in 'abcdefghijklmnop':
        g.goto(U+'#pair-'+L); g.wait_for_timeout(40); t('pair '+L,g.inner_text('#pair-panel h3')==f'Pairing {L.upper()}' and g.locator('.pair-side').count()==2)
    g.screenshot(path=f'{OUT}/d_pair.jpg',type='jpeg',quality=70)
    for a in g.eval_on_selector_all('a[download]','x=>x.map(e=>e.getAttribute("href"))'): files.add(a)
    miss=[f for f in files if not os.path.exists(os.path.join(ROOT,f.split('?')[0]))]; t(f'all {len(files)} download files exist '+str(miss[:3]),not miss)
    with g.expect_download() as d: g.click('.pair-side:first-child a:has-text("Audio")')
    t('download saves a file',d.value.suggested_filename.endswith('.mp3'))
    ids=g.evaluate('()=>{const a=[...document.querySelectorAll("[id]")].map(e=>e.id);return a.filter((x,i)=>a.indexOf(x)!==i)}'); t('no duplicate ids '+str(ids),not ids)
    h=g.eval_on_selector_all('a[href^="#"]','x=>x.map(e=>e.getAttribute("href"))'); t('no empty links',all(len(x)>1 for x in h))
    nm=g.evaluate('()=>[...document.querySelectorAll("a,button,input")].filter(e=>!(e.getAttribute("aria-label")||e.innerText||e.textContent||"").trim()).length'); t(f'all controls have a name ({nm})',nm==0)
    g.goto(U); g.keyboard.press('Tab'); t('skip link first',g.evaluate('document.activeElement.className')=='skip')
    t('no script errors '+str(errs[:2]),not errs)
    m=b.new_context(viewport={'width':375,'height':780},device_scale_factor=2,is_mobile=True); m.route('**/*',lambda r:r.continue_() if '127.0.0.1' in r.request.url else r.abort()); q=m.new_page(); q.goto(U)
    if q.locator('#nav-toggle').count():
        q.screenshot(path=f'{OUT}/m_home.jpg',type='jpeg',quality=70); q.click('#nav-toggle'); t('mobile menu opens',q.is_visible('.nav-link[data-page="results"]')); q.screenshot(path=f'{OUT}/m_menu.jpg',type='jpeg',quality=70); q.click('.nav-link[data-page="results"]'); q.wait_for_timeout(300); t('mobile menu closes',not q.is_visible('#nav-links'))
    for pg in ['home','how-to-use','library','matrix','results','team','build','methodology','pair-f']:
        q.goto(U+'#'+pg); q.wait_for_timeout(200); w=q.evaluate('document.documentElement.scrollWidth'); t(f'mobile {pg} no sideways scroll ({w})',w<=376)
    q.screenshot(path=f'{OUT}/m_pair.jpg',type='jpeg',quality=70); b.close()
print(ok,'passed;',len(bad),'failed'); [print('  FAIL',x) for x in bad]
