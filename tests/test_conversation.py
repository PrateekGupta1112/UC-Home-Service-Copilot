import io,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent import run_agent, gemini_plan
from test_tools import plan
import test_web

Q1='Where exactly is the water leaking from?'
Q2='How much water is leaking?'
OPTIONS=['Tap outlet','Around the handle','From the base','Not sure']
class TestConversation(unittest.TestCase):
    def test_missing_wins_over_model_problem_route(self):
        r=run_agent('Washroom tap is leaking',None,lambda *_:plan(route='problem',missing=Q1,options=OPTIONS))
        self.assertEqual(r['outcome'],'clarify');self.assertEqual(r['question'],Q1);self.assertEqual(r['options'],OPTIONS)
        self.assertNotIn('service',r);self.assertNotIn('lookup_service',r['tools'])
    def test_second_dynamic_question(self):
        prior=[{'question':Q1,'answer':'Around the handle'}]
        r=run_agent('Tap leak\nAround the handle',None,lambda *_:plan(route='clarify',missing=Q2,options=['A few drops','Continuous dripping','Heavy leakage']),prior)
        self.assertEqual(r['question'],Q2);self.assertNotIn('service',r)
    def test_recommend_after_clarity(self):
        prior=[{'question':Q1,'answer':'Around the handle'},{'question':Q2,'answer':'A few drops'}]
        r=run_agent('Washroom tap leaking around handle, a few drops',None,lambda *_:plan(summary='A few drops around the washroom tap handle',guidance='The handle seal or fittings may need inspection. A plumber can confirm the cause.',service_title='Tap handle leak inspection'),prior)
        self.assertEqual(r['outcome'],'explore');self.assertIn('handle',r['guidance']);self.assertEqual(r['service_title'],'Tap handle leak inspection');self.assertIn('lookup_service',r['tools'])
    def test_repeated_question_stops_without_cta(self):
        r=run_agent('Tap leak. Not sure.',None,lambda *_:plan(missing=Q1,options=OPTIONS),[{'question':Q1,'answer':'Not sure'}])
        self.assertEqual(r['outcome'],'uncertain');self.assertNotIn('service',r)
    def test_three_question_limit(self):
        r=run_agent('Tap leak. Not sure.',None,lambda *_:plan(missing=Q1,options=OPTIONS),[{'question':f'Question {i}?','answer':'Not sure'} for i in range(3)])
        self.assertEqual(r['outcome'],'uncertain');self.assertNotIn('service',r)
    def test_no_guidance_means_no_recommendation(self):
        r=run_agent('Tap leak',None,lambda *_:plan(guidance=''))
        self.assertEqual(r['outcome'],'clarify');self.assertNotIn('service',r)
    def test_quote_no_cta_even_if_need_present(self):
        r=run_agent('Repair estimate',None,lambda *_:plan(route='quote',need='present',items=[{'label':'Labour','amount':600}],total=600,itemization_complete=True))
        self.assertEqual(r['outcome'],'quote');self.assertIsNone(r['service']);self.assertNotIn('lookup_service',r['tools'])
    def test_hazard_overrides_clarification(self):
        r=run_agent('Water near socket',None,lambda *_:self.fail('AI should not be called'))
        self.assertEqual(r['outcome'],'urgent')
    def test_invalid_question_fallback_drops_mismatched_choices(self):
        r=run_agent('Tap leak',None,lambda *_:plan(missing='Exact location',options=OPTIONS))
        self.assertEqual(r['outcome'],'clarify');self.assertTrue(r['question'].endswith('?'));self.assertEqual(r['options'],[])
    def test_api_sends_question_answer_to_gemini(self):
        prior=[{'question':Q1,'answer':'Around the handle'}]
        fake=io.BytesIO(json.dumps({'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps(plan())}]}}]}).encode())
        with patch('urllib.request.urlopen',return_value=fake) as req:
            gemini_plan('Tap leak. Around the handle',None,'test-key',prior_questions=prior)
            body=json.loads(req.call_args.args[0].data)
            self.assertEqual(json.loads(body['contents'][0]['parts'][0]['text'])['prior_questions'],prior)
    def test_web_passes_context(self):
        h=test_web.TestWeb(); prior=[{'question':Q1,'answer':'Around the handle'}]
        with patch('app.gemini_plan',return_value=plan(missing=Q2,options=['Few drops','Continuous'])) as m:
            r,b=h.request('/api/assist',{'text':'Tap leak. Around the handle','consent':True,'prior_questions':prior})
            self.assertEqual(r['status'],'200 OK');self.assertEqual(m.call_args.kwargs['prior_questions'],prior)
            self.assertEqual(json.loads(b)['result']['question'],Q2)
    def test_invalid_context(self):
        r,b=test_web.TestWeb().request('/api/assist',{'text':'Tap leak','consent':True,'prior_questions':[{'question':'Missing answer'}]})
        self.assertEqual(r['status'],'400 Bad Request')
    def test_safety_answer_not_omitted(self):
        with patch('app.gemini_plan',side_effect=AssertionError('AI must not run')):
            r,b=test_web.TestWeb().request('/api/assist',{'text':'Tap leak','consent':True,'prior_questions':[{'question':Q1,'answer':'Water near socket'}]})
            self.assertEqual(json.loads(b)['result']['outcome'],'urgent')
# Don't let unittest discover the imported harness a second time.
