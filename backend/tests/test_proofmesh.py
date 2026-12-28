import copy, os, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from proofmesh import crypto
from proofmesh.app import create_app
from proofmesh.network import Network, NetworkError
from proofmesh.planning import validate_input, scout, solve, verify, InputError, NoSolution

class NetworkTests(unittest.TestCase):
    def setUp(self):self.n=Network(':memory:',0)
    def tearDown(self):self.n.close()
    def score(self,aid):return self.n._agent(aid)['score']
    def test_real_collaboration(self):
        t=self.n.wait(self.n.start());self.assertEqual(t['status'],'verified');self.assertEqual(set(t['participants']),{'scout','architect','guardian'});self.assertTrue(verify(t['data'],t['result']['plan'])['valid']);self.assertEqual(t['result']['verification']['scheduled'],6);self.assertGreaterEqual(len([s for s in t['steps'] if s['stage']=='discovery']),3);self.assertEqual(self.n.snapshot()['stats']['receipts'],3);self.assertEqual(self.score('architect'),58)
    def test_receipts_signed_and_bound(self):
        self.n.wait(self.n.start());receipts=self.n.snapshot()['receipts'];self.assertEqual(len(receipts),3)
        for r in receipts:
            self.assertTrue(r['integrity']);self.assertNotEqual(r['body']['agent'],r['body']['attester']);self.assertTrue(crypto.valid(r['public_key'],r['body'],r['signature']));self.assertEqual(crypto.digest(r['artifact']),r['body']['artifact_hash']);tampered={**r['body'],'artifact_hash':'evil'};self.assertFalse(crypto.valid(r['public_key'],tampered,r['signature']))
    def test_impersonation(self):
        victim=self.score('scout');r=self.n.attack('impersonation');self.assertTrue(r['incidents'][0]['blocked']);self.assertTrue(r['victim_score_unchanged']);self.assertEqual(self.score('scout'),victim);self.assertEqual(self.score('phantom'),38)
    def test_forged_signature_no_victim_penalty(self):
        env=self.n._make('phantom','guardian','x','plan',{});env['body']['actor']='scout';env['body']['claimed']='scout';self.assertFalse(self.n.send_external(env)['accepted']);self.assertEqual(self.score('scout'),50)
    def test_replay(self):
        env=self.n._make('phantom','guardian','x','plan',{},claimed='scout');self.assertFalse(self.n.send_external(env)['accepted']);self.assertIn('Replay',self.n.send_external(env)['reason'])
    def test_fabricated_reviews(self):
        self.n.wait(self.n.start());r=self.n.attack('fake_reviews');self.assertEqual(len(r['incidents']),4);self.assertTrue(all(i['blocked'] for i in r['incidents']));self.assertLess(r['beneficiary_after'],r['beneficiary_before']);self.assertEqual(self.n.db.execute('SELECT COUNT(*) FROM reviews').fetchone()[0],1)
    def test_valid_review_duplicate(self):
        t=self.n.wait(self.n.start());env=self.n._make('guardian','architect',t['id'],'review',{'rating':5});self.assertIn('Duplicate',self.n.send_external(env)['reason']);self.assertEqual(self.score('architect'),58)
    def test_bad_work_and_recovery(self):
        t=self.n.wait(self.n.attack('bad_work')['task_id']);self.assertEqual(t['status'],'verified');self.assertIn('phantom',t['participants']);self.assertNotEqual(t['result']['planner'],'phantom');self.assertTrue(verify(t['data'],t['result']['plan'])['valid']);self.assertTrue(any(s['stage']=='recovery' for s in t['steps']));self.assertEqual(self.score('phantom'),30);self.assertFalse(any(r['agent_id']=='phantom' for r in self.n.snapshot()['receipts']))
    def test_backup_discovery(self):
        self.n.set_agent('architect',False);t=self.n.wait(self.n.start());self.assertEqual(t['result']['planner'],'relay')
    def test_no_eligible_agent(self):
        self.n.set_agent('architect',False);self.n.set_agent('relay',False);t=self.n.wait(self.n.start());self.assertEqual(t['status'],'failed');self.assertIsNone(t['result'])
    def test_stop_and_resume(self):
        self.n.delay=.15;tid=self.n.start();self.n.stop();self.n.resume();time.sleep(.2);self.assertEqual(self.n.wait(tid)['status'],'cancelled');self.assertEqual(self.n.snapshot()['stats']['receipts'],0);self.assertEqual(self.n.wait(self.n.start())['status'],'verified')
    def test_halted_blocks_requests(self):
        self.n.stop();self.assertRaises(NetworkError,self.n.start);self.assertRaises(NetworkError,self.n.attack,'impersonation')
    def test_disable_active_agent(self):
        self.n.delay=.2;tid=self.n.start();time.sleep(.04);self.n.set_agent('scout',False);self.assertEqual(self.n.wait(tid)['status'],'cancelled');self.assertEqual(self.n.snapshot()['stats']['receipts'],0)
    def test_permission_gate(self):
        t=self.n.wait(self.n.start());env=self.n._make('scout','architect',t['id'],'plan',{});self.assertIn('Permission',self.n.send_external(env)['reason'])
    def test_malformed_input_rejected(self):
        self.assertRaises(InputError,self.n.start,{'name':'bad'});d=copy.deepcopy(self.n.sample);d['sessions'][0]['attendance']=True;self.assertRaises(InputError,self.n.start,d)
    def test_infeasible_input_no_receipt(self):
        d=copy.deepcopy(self.n.sample);d['sessions'][0]['attendance']=500;t=self.n.wait(self.n.start(d));self.assertEqual(t['status'],'failed');self.assertEqual(self.n.snapshot()['stats']['receipts'],0)
    def test_independent_validator(self):
        d=self.n.sample;p=solve(d,scout(d));self.assertTrue(verify(d,p)['valid']);p['assignments'].append(p['assignments'][0]);self.assertFalse(verify(d,p)['valid'])
    def test_audit_tampering(self):
        self.n.wait(self.n.start());self.assertTrue(self.n.audit_valid());self.n.db.execute("UPDATE events SET message='tampered' WHERE id=1");self.assertFalse(self.n.audit_valid())
    def test_no_private_keys_export(self):
        self.n.wait(self.n.start());state=self.n.snapshot();self.assertNotIn('private_key',str(state));self.assertNotIn(self.n._agent('scout')['private_key'],str(state))
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as dir:
            p=Path(dir)/'network.db';a=Network(p,0);a.wait(a.start());key=a._agent('scout')['public_key'];a.close();b=Network(p,0);self.assertEqual(b._agent('scout')['public_key'],key);self.assertEqual(b.snapshot()['stats']['verified_tasks'],1);self.assertTrue(b.audit_valid());b.close()
    def test_http_operator_and_task(self):
        with TestClient(create_app(self.n)) as c:
            self.assertEqual(c.get('/').status_code,200);self.assertEqual(c.get('/api/state').status_code,200);self.assertEqual(c.post('/api/tasks',json={}).status_code,403);r=c.post('/api/tasks',headers={'X-ProofMesh':'operator'},json={});self.assertEqual(r.status_code,200);self.assertEqual(self.n.wait(r.json()['task_id'])['status'],'verified');self.assertEqual(c.post('/api/tasks',headers={'X-ProofMesh':'operator'},json={'data':{'name':'bad'}}).status_code,400)
    def test_operator_token(self):
        with patch.dict(os.environ,{'PROOFMESH_OPERATOR_TOKEN':'test-only-token'}):
            with TestClient(create_app(self.n)) as c:
                self.assertEqual(c.get('/api/state').status_code,401);self.assertEqual(c.get('/api/state',headers={'Authorization':'Bearer test-only-token'}).status_code,200)

if __name__=='__main__':unittest.main()
