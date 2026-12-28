import os, unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from proofmesh.app import create_app
from proofmesh.database import Postgres, DatabaseUnavailable
from proofmesh.network import Network
from proofmesh.agent_runtime import AgentRuntime

class Offline(Exception):pass
class Driver:
    InterfaceError=Offline
    OperationalError=Offline

class FakeConnection:
    def close(self):pass

class ReconnectTests(unittest.TestCase):
    def adapter(self):
        db=Postgres.__new__(Postgres)
        db.conn=FakeConnection();db.in_tx=False;db.driver=Driver
        db._connect=lambda:setattr(db,'conn',FakeConnection())
        return db
    def test_read_reconnect(self):
        db=self.adapter()
        with patch.object(db,'_raw',side_effect=[Offline('lost'),42]) as raw:
            self.assertEqual(db.execute('SELECT 1'),42)
            self.assertEqual(raw.call_count,2)
    def test_no_write_replay(self):
        db=self.adapter()
        with patch.object(db,'_raw',side_effect=Offline('lost')) as raw:
            with self.assertRaises(DatabaseUnavailable):db.execute('UPDATE settings SET value=?',('1',))
            self.assertEqual(raw.call_count,1)
    def test_no_retry_inside_transaction(self):
        db=self.adapter()
        with patch.object(db,'_raw',side_effect=[None,None,Offline('lost')]) as raw:
            with self.assertRaises(DatabaseUnavailable):
                with db:db.execute('SELECT 1')
            self.assertEqual(raw.call_count,3)
            self.assertFalse(db.in_tx)
            self.assertIsNone(db.conn)
    def test_no_commit_replay(self):
        db=self.adapter()
        with patch.object(db,'_raw',side_effect=[None,None,None,Offline('lost')]) as raw:
            with self.assertRaises(DatabaseUnavailable):
                with db:db.execute('UPDATE settings SET value=?',('1',))
            self.assertEqual(raw.call_count,4)
            self.assertFalse(db.in_tx)
    def test_orphan_task_reconciled(self):
        n=Network(':memory:',0,AgentRuntime(key=''))
        try:
            with n.lock,n.db:
                n.db.execute("INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?,?)",('lost','Interrupted',0,'running','normal','{}','[]','[]',None,None))
            s=n.snapshot()
            self.assertEqual(next(t for t in s['tasks'] if t['id']=='lost')['status'],'cancelled')
            self.assertTrue(n.audit_valid())
            self.assertEqual(n.wait(n.start())['status'],'verified')
        finally:n.close()
    def test_api_storage_failure_returns_safe_json(self):
        n=Network(':memory:',0,AgentRuntime(key=''))
        try:
            with patch.dict(os.environ,{'PROOFMESH_OPERATOR_TOKEN':'unit-test'}),TestClient(create_app(n)) as client:
                with patch.object(n,'snapshot',side_effect=DatabaseUnavailable('secret-do-not-return')):
                    r=client.get('/api/state',headers={'Authorization':'Bearer unit-test'})
                    self.assertEqual(r.status_code,503)
                    self.assertEqual(r.json()['code'],'DATABASE_UNAVAILABLE')
                    self.assertNotIn('secret-do-not-return',r.text)
                    self.assertEqual(client.get('/health').status_code,200)
        finally:n.close()
    def test_groq_cooldown_avoids_repeated_calls(self):
        calls=[]
        def fail(req):
            calls.append(req);return httpx.Response(429,headers={'Retry-After':'60'})
        rt=AgentRuntime(key='unit-test',transport=httpx.MockTransport(fail))
        n=Network(':memory:',0,rt)
        try:
            self.assertEqual(n.wait(n.start())['status'],'verified')
            self.assertEqual(len(calls),1)
        finally:n.close()
if __name__=='__main__':unittest.main()
