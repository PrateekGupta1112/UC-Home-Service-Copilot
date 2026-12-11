import unittest, sys, json, io
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent import run_agent, gemini_plan, AgentError, Budget
from safeguards import prepare_image, clean_text
from tools import check_quote
from PIL import Image
from unittest.mock import patch

def plan(**kw):
    return dict(route='problem',category='plumbing',hazard=False,need='present',summary='Reported tap leak',context='Kitchen',missing='',options=[],guidance='A plumber can inspect the reported leak and confirm the cause.',service_title='Tap inspection',evidence='Tap is leaking',items=[],total=None,itemization_complete=False) | kw

class TestAgent(unittest.TestCase):
    def test_problem(self):
        r=run_agent('Tap leaks',None,lambda *_:plan())
        self.assertEqual(r['outcome'],'explore'); self.assertIn('analyze_problem',r['tools']); self.assertIn('lookup_service',r['tools'])
    def test_urgent_no_ai(self):
        r=run_agent('My switchboard is sparking',None,lambda *_:self.fail('AI should not be called'))
        self.assertEqual(r['outcome'],'urgent'); self.assertEqual(r['tools'],['check_safety'])
    def test_model_safety_override(self):
        r=run_agent('See photo',b'example',lambda *_:plan(hazard=True))
        self.assertEqual(r['outcome'],'urgent'); self.assertNotIn('lookup_service',r['tools'])
    def test_no_need(self):
        r=run_agent('AC works and maintenance is not due',None,lambda *_:plan(route='need',category='ac',need='not_indicated',evidence='No fault or maintenance due'))
        self.assertEqual(r['outcome'],'no_need'); self.assertNotIn('lookup_service',r['tools'])
    def test_unclear(self):
        r=run_agent('Something wrong',None,lambda *_:plan(route='clarify',category='unknown',need='unclear',evidence=''))
        self.assertEqual(r['outcome'],'clarify'); self.assertIn('request_clarification',r['tools'])
    def test_quote_match(self):
        p=plan(route='quote',need='unclear',items=[{'label':'Parts','amount':1200},{'label':'Labour','amount':600},{'label':'Visit','amount':200}],total=2000,itemization_complete=True)
        r=run_agent('Quote for tap',None,lambda *_:p)
        self.assertEqual(r['outcome'],'quote'); self.assertEqual(r['quote']['sum'],'2000.00'); self.assertIn('matches',r['quote']['status']); self.assertIsNone(r['service'])
    def test_quote_mismatch(self):
        q=check_quote(plan(items=[{'label':'Labour','amount':500}],total=900,itemization_complete=True))
        self.assertIn('differs',q['status'])
    def test_quote_missing(self):
        q=check_quote(plan(items=[{'label':'Labour','amount':None}],total=900))
        self.assertIsNone(q['sum']); self.assertIn('Cannot reconcile',q['status'])
    def test_unsupported(self):
        r=run_agent('Paint wall',None,lambda *_:plan(category='other',route='unsupported'))
        self.assertEqual(r['outcome'],'unsupported')
    def test_invalid_plan(self):
        with self.assertRaises(AgentError): run_agent('Test',None,lambda *_:{'route':'book'})
    def test_present_without_evidence(self):
        r=run_agent('Hello',None,lambda *_:plan(evidence=''))
        self.assertEqual(r['outcome'],'clarify')
    def test_image(self):
        b=io.BytesIO(); Image.new('RGB',(10,10)).save(b,format='PNG')
        self.assertTrue(prepare_image(b.getvalue()).startswith(b'\xff\xd8'))
        with self.assertRaises(ValueError): prepare_image(b'bad')
    def test_redaction(self):
        self.assertNotIn('person@example.com',clean_text('person@example.com'))
    def test_missing_key(self):
        with self.assertRaises(AgentError): gemini_plan('test',None,'')
    def test_budget(self):
        b=Budget(1); b.take()
        with self.assertRaises(AgentError): b.take()
    def test_mock_api(self):
        fake=io.BytesIO(json.dumps({'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(plan())}]}}]}).encode())
        with patch('urllib.request.urlopen',return_value=fake) as req:
            p=gemini_plan('tap leak',b'abc','test-key')
            self.assertEqual(p['route'],'problem'); body=json.loads(req.call_args.args[0].data)
            self.assertIn('inlineData',body['contents'][0]['parts'][1])
    def test_fail_closed_api(self):
        with patch('urllib.request.urlopen',side_effect=OSError('offline')):
            with self.assertRaises(AgentError): gemini_plan('tap leak',None,'test-key')
    def test_diagnostic_codes(self):
        for payload,code in [({},'NO_CANDIDATE'),({'candidates':[{'finishReason':'STOP','content':{'parts':[]}}]},'EMPTY_OUTPUT'),({'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'bad json'}]}}]},'INVALID_JSON'),({'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'{}'}]}}]},'INVALID_SCHEMA')]:
            with self.subTest(code=code):
                fake=io.BytesIO(json.dumps(payload).encode())
                with patch('urllib.request.urlopen',return_value=fake):
                    with self.assertRaises(AgentError) as e: gemini_plan('tap leak',None,'test-key')
                    self.assertEqual(e.exception.code,code)
if __name__=='__main__': unittest.main()
