import io,json,unittest,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from agent import AgentError
from test_tools import plan
class TestWeb(unittest.TestCase):
    def request(self,path='/',payload=None):
        b=json.dumps(payload).encode() if payload is not None else b''; result={}
        def start(s,h):result.update(status=s,headers=dict(h))
        env={'PATH_INFO':path,'REQUEST_METHOD':'POST' if payload is not None else 'GET','CONTENT_LENGTH':str(len(b)),'CONTENT_TYPE':'application/json','HTTP_HOST':'localhost:8000','wsgi.input':io.BytesIO(b)}
        data=b''.join(app.application(env,start));return result,data
    def test_static(self):
        for path in ('/','/ui.js','/style.css'):
            r,b=self.request(path);self.assertEqual(r['status'],'200 OK');self.assertTrue(b)
    def test_consent(self):
        r,b=self.request('/api/assist',{'text':'Tap leak'});self.assertEqual(r['status'],'400 Bad Request')
    def test_followup(self):
        with patch.object(app,'gemini_plan',return_value=plan(route='clarify',missing='Is the water flow low only in this tap, or across other taps as well?',options=['Only this tap','Across other taps too','Not sure'])):
            r,b=self.request('/api/assist',{'text':'Low water flow','consent':True});self.assertEqual(json.loads(b)['result']['question'],'Is the water flow low only in this tap, or across other taps as well?')
        with patch.object(app,'gemini_plan',return_value=plan()):
            r,b=self.request('/api/assist',{'text':'Low water flow\nCustomer follow-up: Only this tap','consent':True});x=json.loads(b);self.assertEqual(x['result']['outcome'],'explore');self.assertIn('lookup_service',x['trace']['tools']);self.assertNotIn('text',x['trace'])
    def test_quote(self):
        with patch.object(app,'gemini_plan',return_value=plan(route='quote',need='unclear',items=[{'label':'Labour','amount':600},{'label':'Parts','amount':1200}],total=1800,itemization_complete=True)):
            r,b=self.request('/api/assist',{'text':'Quote for tap','mode':'quote','consent':True});self.assertEqual(json.loads(b)['result']['quote']['sum'],'1800.00')
    def test_safety(self):
        with patch.object(app,'gemini_plan',side_effect=AssertionError('Must not invoke AI')):
            r,b=self.request('/api/assist',{'text':'My switchboard is sparking','consent':True});self.assertEqual(json.loads(b)['result']['outcome'],'urgent')
    def test_error(self):
        with patch.object(app,'gemini_plan',side_effect=AgentError('No recommendation generated','NETWORK_ERROR')):
            r,b=self.request('/api/assist',{'text':'Low water flow','consent':True});self.assertEqual(json.loads(b)['code'],'NETWORK_ERROR')
