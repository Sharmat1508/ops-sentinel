import unittest,json,threading,urllib.request,urllib.error
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from sentinel.data import metrics,incidents,search,db
from sentinel.agent import analyze,claude_draft
from sentinel.mcp_client import MCPClient
import app
class DataTests(unittest.TestCase):
 def test_weighted_kpi(self):
  m=metrics('All'); self.assertEqual(m['periods']['previous']['otp'],92); self.assertEqual(m['periods']['latest']['otp'],86); self.assertEqual(m['delta_pp'],-6); self.assertEqual(len(m['daily']),14)
 def test_region(self): self.assertEqual(metrics('North')['delta_pp'],-10)
 def test_invalid_region(self):
  with self.assertRaises(ValueError): metrics("All' OR 1=1")
 def test_read_only(self):
  c=db()
  try:
   with self.assertRaises(Exception): c.execute('DELETE FROM metrics')
  finally:c.close()
 def test_incident_rank(self): self.assertEqual(incidents('All')['categories'][0]['category'],'Equipment')
 def test_retrieval(self): self.assertEqual(search('equipment maintenance fault backlog',1)['matches'][0]['id'],'POL-02')
 def test_invalid_search(self):
  with self.assertRaises(ValueError): search('test',99)
 def test_empty_retrieval(self): self.assertEqual(search('xyzzy')['matches'],[])
class MCPTests(unittest.TestCase):
 def test_roundtrip(self):
  with MCPClient() as c:
   self.assertEqual(len(c.tools),3); self.assertEqual(c.call('get_performance_metrics',{'region':'All'})['delta_pp'],-6)
   with self.assertRaises(ValueError): c.call('get_incident_breakdown',{'region':'invalid'})
   self.assertEqual([a['status'] for a in c.audit],['ok','error'])
 def test_unknown_tool(self):
  with MCPClient() as c:
   with self.assertRaises(ValueError): c.call('write_database',{})
 def test_workflow(self):
  r=analyze(); self.assertEqual(len(r['audit']),3); self.assertEqual(r['status'],'pending_review'); self.assertIn('not proof of causation',r['draft'])
 def test_claude_mock_tool_loop_and_scope(self):
  responses=[{'content':[{'type':'tool_use','id':'a','name':'get_performance_metrics','input':{'region':'South'}},{'type':'tool_use','id':'b','name':'get_performance_metrics','input':{'region':'North'}}],'stop_reason':'tool_use'}, {'content':[{'type':'text','text':'Draft with evidence'}],'stop_reason':'end_turn'}]; sent=[]
  def fake(msgs,tools): sent.append(json.loads(json.dumps(msgs))); return responses.pop(0)
  with MCPClient() as c:
   self.assertEqual(claude_draft(c,'North',{},fake),'Draft with evidence'); self.assertEqual(len(c.audit),1)
  self.assertTrue(sent[1][-1]['content'][0]['is_error']); self.assertIn('delta_pp',sent[1][-1]['content'][1]['content'])
class HTTPTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler); cls.url='http://127.0.0.1:'+str(cls.server.server_port); cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True); cls.thread.start()
 @classmethod
 def tearDownClass(cls): cls.server.shutdown(); cls.server.server_close(); cls.thread.join()
 def post(self,path,body,token=True):
  headers={'Content-Type':'application/json'}
  if token: headers['X-Sentinel-Token']=app.TOKEN
  req=urllib.request.Request(self.url+path,data=json.dumps(body).encode(),headers=headers)
  try:
   with urllib.request.urlopen(req) as r:return r.status,json.load(r)
  except urllib.error.HTTPError as e:return e.code,json.load(e)
 def test_home(self):
  with urllib.request.urlopen(self.url+'/') as r:self.assertIn(b'OpsSentinel',r.read())
 def test_approval(self):
  code,r=self.post('/api/analyze',{'region':'All'});self.assertEqual(code,200)
  code,r=self.post('/api/review',{'id':r['id'],'decision':'approved'});self.assertEqual(r['status'],'approved');self.assertEqual(self.post('/api/review',{'id':r['id'],'decision':'rejected'})[0],409)
 def test_rejection(self):
  _,r=self.post('/api/analyze',{'region':'South'});self.assertEqual(self.post('/api/review',{'id':r['id'],'decision':'rejected'})[1]['status'],'rejected')
 def test_token_required(self): self.assertEqual(self.post('/api/analyze',{},False)[0],403)
 def test_cloud_consent(self): self.assertEqual(self.post('/api/analyze',{'mode':'claude'})[0],400)
 def test_invalid_input(self): self.assertEqual(self.post('/api/analyze',{'region':'unknown'})[0],400)
if __name__=='__main__': unittest.main()
