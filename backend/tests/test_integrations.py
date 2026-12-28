import json,os,unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from proofmesh.app import create_app
from proofmesh.network import Network
from proofmesh.agent_runtime import AgentRuntime

class IntegrationTests(unittest.TestCase):
    def test_groq_tool_call_and_real_mcp(self):
        calls=[]
        def response(req):
            body=json.loads(req.content);calls.append(body['tool_choice']['function']['name'])
            self.assertEqual(req.headers['authorization'],'Bearer test-not-real')
            return httpx.Response(200,json={'choices':[{'message':{'tool_calls':[{'function':{'name':calls[-1],'arguments':json.dumps({'reason':'Use the assigned verification tool.'})}}]}}]})
        n=Network(':memory:',0,AgentRuntime(key='test-not-real',transport=httpx.MockTransport(response)))
        try:
            t=n.wait(n.start());self.assertEqual(t['status'],'verified');self.assertEqual(calls,['inventory_scan','schedule_optimize','verify_schedule'])
            self.assertEqual([x['detail']['mode'] for x in t['steps'] if x['stage']=='mcp'],['Groq tool call']*3)
        finally:n.close()
    def test_groq_rate_limit_fallback(self):
        n=Network(':memory:',0,AgentRuntime(key='test-not-real',transport=httpx.MockTransport(lambda r:httpx.Response(429))))
        try:
            t=n.wait(n.start());self.assertEqual(t['status'],'verified');self.assertTrue(all(x['detail']['mode']=='deterministic fallback' for x in t['steps'] if x['stage']=='mcp'))
        finally:n.close()
    def test_mcp_transport_and_auth(self):
        n=Network(':memory:',0,AgentRuntime(key=''))
        try:
            with patch.dict(os.environ,{'PROOFMESH_OPERATOR_TOKEN':'test-token'}),TestClient(create_app(n)) as c:
                h={'Accept':'application/json, text/event-stream','Authorization':'Bearer test-token'}
                body={'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'proofmesh-test','version':'1'}}}
                self.assertEqual(c.post('/mcp',json=body).status_code,401)
                r=c.post('/mcp',headers=h,json=body);self.assertEqual(r.status_code,200,r.text)
                v=r.json()['result']['protocolVersion'];h['MCP-Protocol-Version']=v
                r=c.post('/mcp',headers=h,json={'jsonrpc':'2.0','id':2,'method':'tools/list','params':{}});self.assertEqual(r.status_code,200,r.text);self.assertIn('discover_agents',[x['name'] for x in r.json()['result']['tools']])
                r=c.post('/mcp',headers=h,json={'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'network_state','arguments':{}}});self.assertEqual(r.status_code,200,r.text);self.assertFalse(r.json()['result'].get('isError',False))
        finally:n.close()
    def test_neon_optional(self):
        url=os.getenv('PROOFMESH_TEST_DATABASE_URL')
        if not url:self.skipTest('Set a disposable Neon test database URL to exercise PostgreSQL')
        n=Network(url,0,AgentRuntime(key=''))
        try:
            n.resume();t=n.wait(n.start());self.assertEqual(t['status'],'verified');self.assertEqual(n.database_kind,'Neon PostgreSQL');self.assertTrue(n.audit_valid())
        finally:n.close()
if __name__=='__main__':unittest.main()
