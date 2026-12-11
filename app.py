"""Independent mobile-first Copilot; no UC integration. Local: python app.py."""
import os, json, base64, time, tomllib, threading
from pathlib import Path
from datetime import datetime, timezone
from wsgiref.simple_server import make_server
from agent import run_agent, gemini_plan, AgentError, Budget, DEFAULT_MODEL
from safeguards import prepare_image, clean_text, MAX_TEXT
ROOT=Path(__file__).resolve().parent
BUDGET=Budget(80)
LOCK=threading.BoundedSemaphore(3)

def setting(key, default=''):
    if key in os.environ: return os.environ[key]
    try:
        with (ROOT/'.streamlit/secrets.toml').open('rb') as f: return str(tomllib.load(f).get(key,default))
    except (OSError, ValueError): return default

def application(environ, start_response):
    path=environ.get('PATH_INFO','/'); method=environ.get('REQUEST_METHOD')
    def send(status,data,typ='application/json; charset=utf-8'):
        if isinstance(data,dict): data=json.dumps(data,ensure_ascii=False).encode()
        start_response(status,[('Content-Type',typ),('Content-Length',str(len(data))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('Content-Security-Policy',"default-src 'self'; img-src 'self' data: blob:; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")]); return [data]
    files={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/ui.js':('ui.js','text/javascript; charset=utf-8')}
    if method=='GET' and path in files:
        name,typ=files[path]; return send('200 OK',(ROOT/'static'/name).read_bytes(),typ)
    if method=='GET' and path=='/api/status': return send('200 OK',{'configured':bool(setting('GEMINI_API_KEY'))})
    if path!='/api/assist' or method!='POST': return send('404 Not Found',{'error':'Not found'})
    if environ.get('HTTP_ORIGIN') and environ['HTTP_ORIGIN'].split('://',1)[-1]!=environ.get('HTTP_HOST'): return send('403 Forbidden',{'error':'Origin not permitted'})
    if not LOCK.acquire(blocking=False): return send('429 Too Many Requests',{'error':'Copilot is busy. Try again shortly.','code':'BUSY'})
    start=time.monotonic()
    try:
        size=int(environ.get('CONTENT_LENGTH') or 0)
        if not 0<size<=7_200_000: raise ValueError('Request too large or empty.')
        if not environ.get('CONTENT_TYPE','').startswith('application/json'): raise ValueError('Invalid request format.')
        p=json.loads(environ['wsgi.input'].read(size))
        if not isinstance(p,dict) or p.get('consent') is not True: raise ValueError('Consent is required.')
        text=p.get('text',''); mode=p.get('mode','auto')
        if not isinstance(text,str) or len(text)>MAX_TEXT: raise ValueError('Please shorten the conversation or start a new task.')
        if mode not in ('auto','problem','quote','need'): raise ValueError('Invalid task.')
        prior=p.get('prior_questions',[])
        if not isinstance(prior,list) or len(prior)>12: raise ValueError('Invalid conversation context.')
        for pair in prior:
            if not isinstance(pair,dict) or not isinstance(pair.get('question'),str) or not isinstance(pair.get('answer'),str) or len(pair['question'])>600 or len(pair['answer'])>MAX_TEXT: raise ValueError('Invalid conversation turn.')
        prior=[{'question':clean_text(x['question']), 'answer':clean_text(x['answer'])} for x in prior]
        if sum(len(x['question'])+len(x['answer']) for x in prior)>9000: raise ValueError('Conversation too long.')
        img=prepare_image(base64.b64decode(p['image'],validate=True)) if p.get('image') else None
        if not text.strip() and not img: raise ValueError('Describe the issue or attach a photo.')
        prefix={'auto':'','problem':'','quote':'Selected UI hint: quote review (infer actual intent from customer words).\n','need':'Selected UI hint: need check (infer actual intent from customer words).\n'}[mode]
        # Include answers in safety screening, even if a malformed client omits them from text.
        safety_text=prefix+text
        for pair in prior:
            if pair['answer'] not in safety_text: safety_text+='\n'+pair['answer']
        result=run_agent(safety_text,img,lambda t,i:gemini_plan(t,i,setting('GEMINI_API_KEY'),setting('GEMINI_MODEL',DEFAULT_MODEL),BUDGET,prior_questions=prior),prior_questions=prior)
        trace={'time_utc':datetime.now(timezone.utc).isoformat(),'status':'ok','route':result['route'],'outcome':result['outcome'],'tools':result['tools'],'ai_used':result['ai_used'],'image_used':bool(img and result['ai_used']), 'image_accepted':bool(img),'elapsed_ms':round((time.monotonic()-start)*1000)}
        return send('200 OK',{'result':result,'trace':trace})
    except AgentError as e: return send('502 Bad Gateway',{'error':str(e),'code':e.code})
    except (ValueError,TypeError,KeyError) as e: return send('400 Bad Request',{'error':'Check the description, consent and JPG/PNG file (5 MB max).','code':'INPUT_ERROR'})
    except Exception: return send('500 Internal Server Error',{'error':'Copilot could not complete this request. No recommendation generated.','code':'SERVER_ERROR'})
    finally: LOCK.release()

if __name__=='__main__':
    host='127.0.0.1'; port=int(os.environ.get('PORT','8000'))
    print(f'Open http://{host}:{port} in your browser',flush=True)
    with make_server(host,port,application) as server: server.serve_forever()
