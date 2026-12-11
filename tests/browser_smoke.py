"""Optional mocked-Gemini browser smoke test. Requires playwright + Chromium.
Run from project root: python tests/browser_smoke.py
No network calls or API key needed. Not a live AI quality test.
"""
import os, sys, io, json
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from test_tools import plan
from test_conversation import Q1, Q2, OPTIONS

calls=[]
def mock_ai(text,image,key,model,budget,prior_questions=None):
    calls.append({'text':text,'prior':prior_questions,'image':bool(image)})
    if not prior_questions:
        return plan(route='problem',missing=Q1,options=OPTIONS)
    if len(prior_questions)==1:
        assert prior_questions[0]=={'question':Q1,'answer':'Around the handle'}
        return plan(route='clarify',missing=Q2,options=['A few drops','Continuous dripping','Heavy leakage'])
    assert prior_questions[-1]=={'question':Q2,'answer':'A few drops'}
    return plan(summary='A few drops leaking around the washroom tap handle',guidance='The handle seal or fittings may need inspection. A plumber can confirm the cause.',service_title='Tap handle leak inspection')

def wsgi_fetch(path,method='GET',body=''):
    data=body.encode();out={}
    def start(status,headers): out['status']=int(status.split()[0])
    env={'PATH_INFO':path,'REQUEST_METHOD':method,'CONTENT_LENGTH':str(len(data)),'CONTENT_TYPE':'application/json','HTTP_HOST':'offline.test','wsgi.input':io.BytesIO(data)}
    out['body']=b''.join(app.application(env,start)).decode();return out

# Browser localhost navigation is blocked in this environment. Load the actual
# HTML/CSS/JS into Chromium and bridge fetch to the real WSGI handler in memory.
# This exercises DOM and API logic, not network transport or CSP enforcement.
with patch.object(app,'gemini_plan',side_effect=mock_ai), patch.object(app,'setting',side_effect=lambda key,default='': 'mock' if key=='GEMINI_API_KEY' else default):
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':430,'height':900},device_scale_factor=1)
        errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        static=Path(__file__).resolve().parents[1]/'static'
        page.set_content((static/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','').replace('<script defer src="/ui.js"></script>',''))
        page.add_style_tag(content=(static/'style.css').read_text())
        page.expose_function('wsgiFetch',wsgi_fetch)
        page.evaluate("window.fetch = async (path, opts={}) => { const r = await window.wsgiFetch(path, opts.method || 'GET', opts.body || ''); return new Response(r.body, {status:r.status, headers:{'Content-Type':'application/json'}}); }")
        page.add_script_tag(content=(static/'ui.js').read_text())
        expect(page.get_by_text('Your home problems. Simplified.')).to_be_visible()
        page.get_by_role('button',name='Help',exact=True).click()
        page.get_by_role('button',name='New · Home Service Copilot',exact=False).click()
        expect(page.get_by_text('Hi! How can I help you today?')).to_be_visible()
        page.get_by_role('checkbox').check()
        page.get_by_role('textbox',name='Your message').fill('My washroom tap is leaking')
        page.get_by_role('button',name='Send message').click()
        expect(page.get_by_text(Q1,exact=True)).to_be_visible(timeout=10000)
        expect(page.get_by_role('link',name='Explore Urban Company services',exact=False)).to_have_count(0)
        if os.environ.get('SCREENSHOT_DIR'):
            page.get_by_text(Q1,exact=True).scroll_into_view_if_needed()
            page.screenshot(path=str(Path(os.environ['SCREENSHOT_DIR'])/'v4_followup.png'),full_page=True)
        page.get_by_role('button',name='Around the handle',exact=True).click()
        expect(page.get_by_text(Q2,exact=True)).to_be_visible()
        expect(page.get_by_role('button',name='Around the handle',exact=True)).to_have_count(0)
        expect(page.get_by_role('link',name='Explore Urban Company services',exact=False)).to_have_count(0)
        # Verify custom typed answer as well as the quick-answer path.
        page.get_by_role('textbox',name='Your message').fill('A few drops')
        page.get_by_role('button',name='Send message').click()
        expect(page.get_by_text('Tap handle leak inspection',exact=True)).to_be_visible()
        expect(page.get_by_role('link',name='Explore Urban Company services',exact=False)).to_be_visible()
        expect(page.get_by_text('What to confirm',exact=True)).to_have_count(0)
        expect(page.get_by_role('button',name='Copy my problem summary')).to_be_visible()
        if os.environ.get('SCREENSHOT_DIR'):
            page.screenshot(path=str(Path(os.environ['SCREENSHOT_DIR'])/'v4_guidance.png'),full_page=True)
        assert len(calls)==3 and not errors,(calls,errors)
        page.get_by_role('button',name='Start a new task').click()
        expect(page.get_by_role('checkbox')).not_to_be_checked()
        page.get_by_role('checkbox').check()
        page.get_by_role('textbox',name='Your message').fill('My switchboard is sparking')
        page.get_by_role('button',name='Send message').click()
        expect(page.get_by_text('Possible safety hazard')).to_be_visible()
        expect(page.get_by_role('link',name='Explore Urban Company services',exact=False)).to_have_count(0)
        assert len(calls)==3, 'Safety should bypass Gemini'
        browser.close()
        print('PASS: mobile viewport, Home → Help → Copilot, two follow-ups, quick + typed answers, exact Q&A context, CTA gating, result, reset and urgent safety override (mocked AI).')
