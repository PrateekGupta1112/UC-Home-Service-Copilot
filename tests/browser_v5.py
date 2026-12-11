"""Offline browser regression for V5; requires Playwright/Chromium."""
import os,sys,io,json
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from test_tools import plan
calls=[]
def fake(text,image,*args,**kwargs):
    calls.append((text,bool(image)))
    if image: return plan(route='clarify',need='unclear',missing='What issue are you experiencing with the tap?',options=['Low water flow','No problem'],visual_observation='Two-handle tap.',visual_limitation='No active leakage is visible in this still image.')
    return plan(route='unsupported',category='other')
def bridge(path,method='GET',body=''):
    data=body.encode();out={}
    def start(s,h):out['status']=int(s.split()[0])
    env={'PATH_INFO':path,'REQUEST_METHOD':method,'CONTENT_LENGTH':str(len(data)),'CONTENT_TYPE':'application/json','HTTP_HOST':'offline.test','wsgi.input':io.BytesIO(data)}
    out['body']=b''.join(app.application(env,start)).decode();return out
with patch.object(app,'gemini_plan',side_effect=fake),patch.object(app,'setting',side_effect=lambda k,d='':'mock' if k=='GEMINI_API_KEY' else d),sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
    page=browser.new_page(viewport={'width':430,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    static=Path(__file__).resolve().parents[1]/'static'
    page.set_content((static/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','').replace('<script defer src="/ui.js"></script>',''))
    page.add_style_tag(content=(static/'style.css').read_text());page.expose_function('wsgiFetch',bridge)
    page.evaluate("window.fetch=async(path,opts={})=>{const r=await window.wsgiFetch(path,opts.method||'GET',opts.body||'');return new Response(r.body,{status:r.status,headers:{'Content-Type':'application/json'}})}")
    page.add_script_tag(content=(static/'ui.js').read_text());page.get_by_role('button',name='Try now →').click();page.get_by_role('checkbox').check()
    expect(page.get_by_text('Photos: JPG or PNG · 5 MB max · up to 16 MP')).to_be_visible()
    page.get_by_role('textbox').fill('Can you help?');page.locator('input[type=file]').set_input_files({'name':'big.jpg','mimeType':'image/jpeg','buffer':b'x'*(5*1024*1024+1)})
    expect(page.get_by_text('Photo not attached')).to_be_visible();expect(page.get_by_role('button',name='Send message')).to_be_disabled();page.get_by_role('textbox').press('Enter');assert not calls
    buf=io.BytesIO();Image.new('RGB',(30,30)).save(buf,format='JPEG');page.locator('input[type=file]').set_input_files({'name':'tap.jpg','mimeType':'image/jpeg','buffer':buf.getvalue()})
    expect(page.get_by_text('Photo attached · ready to send')).to_be_visible();expect(page.get_by_alt_text('Selected photo preview')).to_be_visible();page.get_by_role('button',name='Send message').click()
    expect(page.get_by_text('Two-handle tap.')).to_be_visible();expect(page.get_by_text('No active leakage is visible in this still image.')).to_be_visible();assert calls[-1][1]
    page.get_by_role('button',name='New conversation').click();page.get_by_role('button',name='Check my quotation',exact=False).click();page.get_by_role('button',name='New conversation').click();page.get_by_role('checkbox').check();page.get_by_role('textbox').fill('I need complete house rewiring. Can UC handle this?');page.get_by_role('button',name='Send message').click()
    expect(page.get_by_text('Let’s check if the service is right for you')).to_be_visible();expect(page.get_by_role('link',name='Explore Urban Company services',exact=False)).to_have_count(0);assert calls[-1][0]=='I need complete house rewiring. Can UC handle this?';assert not errors,errors
    browser.close();print('PASS: V5 oversized image blocks submission, valid image preview and visual evidence, new conversation clears quote mode, specialised confidence route (mocked AI).')
