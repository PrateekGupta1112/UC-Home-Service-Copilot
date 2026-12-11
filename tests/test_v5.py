import io,json,unittest
from unittest.mock import patch
from PIL import Image
from agent import run_agent
from test_tools import plan
from tools import check_quote
import test_web

class TestV5(unittest.TestCase):
    def test_specialised_gate_even_if_model_misroutes(self):
        r=run_agent('I need to replace the entire electrical wiring of my three-bedroom house. Can Urban Company handle this work?',None,lambda *_:plan(route='unsupported',category='other'))
        self.assertEqual(r['outcome'],'confidence')
        self.assertFalse(r['confidence']['allow_uc_link'])
        self.assertNotIn('lookup_service',r['tools'])
        self.assertIn('assess_service_confidence',r['tools'])
    def test_confidence_route(self):
        r=run_agent('Can UC handle my tap repair? I prefer my familiar plumber.',None,lambda *_:plan(route='confidence',provider_concern='You prefer a familiar plumber.'))
        self.assertEqual(r['outcome'],'confidence');self.assertIn('familiar plumber',r['confidence']['concern']);self.assertNotIn('service',r)
    def test_image_context_observation(self):
        r=run_agent('Can you help?',b'img',lambda *_:plan(route='clarify',need='unclear',missing='What issue are you experiencing with the tap?',visual_observation='Two-handle mixer tap with deposits.',visual_limitation='No active leakage is visible; this does not rule out a leak.'))
        self.assertEqual(r['outcome'],'clarify');self.assertIn('Two-handle',r['visual_observation']);self.assertIn('does not rule out',r['visual_limitation']);self.assertNotIn('service',r)
    def test_hazard_overrides_confidence(self):
        r=run_agent('I need rewiring, switchboard producing sparks',None,lambda *_:self.fail('AI should not run'))
        self.assertEqual(r['outcome'],'urgent');self.assertEqual(r['hazard_type'],'electrical')
    def test_quote_difference(self):
        q=check_quote(plan(items=[{'label':'Parts','amount':1200},{'label':'Labour','amount':600},{'label':'Visit','amount':200}],total=2300,itemization_complete=True))
        self.assertEqual(q['difference'],'300.00');self.assertEqual(q['direction'],'higher')
    def test_auto_mode_without_quote_prefix(self):
        with patch('app.gemini_plan',return_value=plan(route='confidence',provider_concern='Provider fit')) as m:
            r,b=test_web.TestWeb().request('/api/assist',{'mode':'auto','text':'Can UC repair my tap?','consent':True})
            self.assertEqual(r['status'],'200 OK');self.assertEqual(m.call_args.args[0],'Can UC repair my tap?');self.assertEqual(json.loads(b)['result']['outcome'],'confidence')
    def test_oversize_image_rejected(self):
        import base64
        r,b=test_web.TestWeb().request('/api/assist',{'mode':'auto','text':'Can you help?','consent':True,'image':base64.b64encode(b'x'*(5*1024*1024+1)).decode()})
        self.assertEqual(r['status'],'400 Bad Request')
    def test_image_accepted_but_not_sent_for_immediate_hazard(self):
        import base64
        buf=io.BytesIO();Image.new('RGB',(12,12)).save(buf,format='JPEG')
        with patch('app.gemini_plan',side_effect=AssertionError('No AI for hazard')):
            r,b=test_web.TestWeb().request('/api/assist',{'text':'Sparks from switchboard','consent':True,'image':base64.b64encode(buf.getvalue()).decode()})
        t=json.loads(b)['trace'];self.assertTrue(t['image_accepted']);self.assertFalse(t['image_used'])
# Avoid duplicate discovery of imported TestCase.
