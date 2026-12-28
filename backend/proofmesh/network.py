"""Single-process Neon/SQLite demo network. All mutations serialized by RLock.
Operator controls and agent credentials are separate; agents sign their own messages.
"""
import json, math, os, sqlite3, threading, time, uuid, logging
from .database import DatabaseUnavailable
from pathlib import Path
from . import crypto
from .planning import validate_input, scout, solve, verify, Cancelled, NoSolution

ROOT=Path(__file__).resolve().parents[1]
PROFILES=[
 ('scout','Scout','Resource intelligence','Campus Lab','inventory', ['read_data','send_inventory'],95,0),
 ('architect','Architect','Constraint planner','Planning Studio','planning',['read_inventory','submit_plan'],97,0),
 ('guardian','Guardian','Independent verifier','Verification Lab','verification',['read_data','read_plan','submit_verdict','review'],98,0),
 ('relay','Relay','Reserve planner','Operations Lab','planning',['read_inventory','submit_plan'],90,0),
 ('phantom','Phantom','Adversarial planner','Red Team','planning',['read_inventory','submit_plan','review'],100,1),
 ('echo-1','Echo One','Synthetic review account','Red Team A','review',['review'],80,1),
 ('echo-2','Echo Two','Synthetic review account','Red Team B','review',['review'],80,1),
 ('echo-3','Echo Three','Synthetic review account','Red Team C','review',['review'],80,1),
 ('supervisor','Network supervisor','System attestation','Local operator','system',['attest'],100,0),
]
SCOPE={'inventory':'send_inventory','plan':'submit_plan','verdict':'submit_verdict','review':'review'}

def jd(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def jl(v):return json.loads(v)
def now():return time.time()
class NetworkError(ValueError):pass

class Network:
    def __init__(self,path='runtime/proofmesh.db',delay=.65,runtime=None):
        self.lock=threading.RLock();self.delay=delay;self.cancelled=set();self.workers={}
        from .database import open_database
        from .agent_runtime import AgentRuntime
        self.db,self.database_kind=open_database(path)
        self.runtime=runtime or AgentRuntime()
        with self.lock,self.db:
            for aid,name,role,owner,skill,scopes,cap,adv in PROFILES:
                if self._agent(aid):continue
                private,public=crypto.keypair()
                self.db.execute('INSERT INTO agents(id,name,role,owner,skill,scopes,capability,adversarial,private_key,public_key,score) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(aid,name,role,owner,skill,jd(scopes),cap,adv,private,public,50))
            # A process restart cannot resume a partially executed task safely.
            for t in self.db.execute("SELECT id FROM tasks WHERE status='running'").fetchall():
                self.db.execute("UPDATE tasks SET status='cancelled',error='Server restarted' WHERE id=?",(t['id'],));self._event('control','supervisor',t['id'],'Interrupted task cancelled on restart')
            if not self.db.execute('SELECT 1 FROM events LIMIT 1').fetchone():self._event('system','supervisor',None,'Network initialized with runtime-generated Ed25519 identities')
        self.sample=validate_input(jl((ROOT/'data/campus.json').read_text()))
    def close(self):
        with self.lock,self.db:
            for t in self.db.execute("SELECT id FROM tasks WHERE status='running'").fetchall():
                self.cancelled.add(t['id']);self.db.execute("UPDATE tasks SET status='cancelled',error='Server shutdown' WHERE id=?",(t['id'],))
        for t in list(self.workers.values()):t.join(timeout=16)
        with self.lock:self.db.close()
    def _agent(self,aid):return self.db.execute('SELECT * FROM agents WHERE id=?',(aid,)).fetchone()
    def _task(self,tid):return self.db.execute('SELECT * FROM tasks WHERE id=?',(tid,)).fetchone()
    def _halted(self):return self.db.execute("SELECT value FROM settings WHERE key='halted'").fetchone()[0]=='1'
    def _event(self,kind,actor,task,message,detail=None):
        last=self.db.execute('SELECT hash FROM events ORDER BY id DESC LIMIT 1').fetchone();prev=last[0] if last else '0'*64
        body={'created':now(),'kind':kind,'actor':actor,'task_id':task,'message':message,'detail':detail or {},'prev_hash':prev}
        self.db.execute('INSERT INTO events(created,kind,actor,task_id,message,detail,prev_hash,hash) VALUES(?,?,?,?,?,?,?,?)',(body['created'],kind,actor,task,message,jd(body['detail']),prev,crypto.digest(body)))
    def _score(self,aid,delta,reason,task=None):
        agent=self._agent(aid);before=agent['score'];after=max(0,min(100,before+delta))
        self.db.execute('UPDATE agents SET score=? WHERE id=?',(after,aid));self._event('trust',aid,task,reason,{'before':before,'after':after,'delta':after-before});return before,after
    def _incident(self,attack,actor,attempt,response,delta,tid=None,blocked=True):
        before,after=self._score(actor,delta,f'{attack}: {response}',tid)
        item={'id':uuid.uuid4().hex[:12],'created':now(),'attack':attack,'actor':actor,'attempt':attempt,'response':response,'before_score':before,'after_score':after,'blocked':int(blocked),'task_id':tid}
        self.db.execute('INSERT INTO incidents VALUES(:id,:created,:attack,:actor,:attempt,:response,:before_score,:after_score,:blocked,:task_id)',item)
        self._event('incident',actor,tid,response,item);return item
    def _public(self,a):
        return {k:(jl(a[k]) if k=='scopes' else bool(a[k]) if k in ('enabled','adversarial') else a[k]) for k in a.keys() if k!='private_key'}
    def _task_public(self,t):
        if not t:raise NetworkError('Task not found')
        return {k:jl(t[k]) if k in ('data','participants','steps','result') and t[k] is not None else t[k] for k in t.keys()}
    def _check_live(self,tid):
        t=self._task(tid)
        if self._halted() or not t or t['status']!='running' or tid in self.cancelled:raise Cancelled('Operator stop or task no longer active')
    def _pause(self,tid):
        # Keep artificial presentation pacing outside the lock; real work is not simulated.
        end=time.monotonic()+self.delay
        while time.monotonic()<end:
            with self.lock:self._check_live(tid)
            time.sleep(min(.05,max(0,end-time.monotonic())))
    def _step(self,tid,stage,aid,note,detail=None):
        t=self._task(tid);steps=jl(t['steps']);steps.append({'stage':stage,'agent':aid,'note':note,'detail':detail or {},'time':now()})
        self.db.execute('UPDATE tasks SET steps=? WHERE id=?',(jd(steps),tid));self._event(stage,aid,tid,note,detail)
    def _discover(self,tid,requester,skill,allow_bad=False,excluded=()):
        self._check_live(tid); candidates=[]
        for a in self.db.execute('SELECT * FROM agents WHERE skill=? ORDER BY id',(skill,)):
            if not a['enabled'] or a['id'] in excluded or a['id']==requester or (a['adversarial'] and not allow_bad):continue
            # A verified key proves possession, not competence. Capability is a synthetic registry claim.
            if not crypto.valid(a['public_key'],{'challenge':tid,'agent':a['id']},crypto.sign(a['private_key'],{'challenge':tid,'agent':a['id']})):continue
            score=round(.5*a['capability']+.3*a['score']+20,2)
            candidates.append({'id':a['id'],'score':score,'capability':a['capability'],'reputation':a['score']})
        candidates.sort(key=lambda a:(-a['score'],a['id']))
        if not candidates:raise NetworkError(f'No available agent for {skill}')
        selected=candidates[0]['id'];t=self._task(tid);participants=jl(t['participants'])
        if selected not in participants:participants.append(selected);self.db.execute('UPDATE tasks SET participants=? WHERE id=?',(jd(participants),tid))
        self._step(tid,'discovery',requester,f'Selected {selected} for {skill} using capability, trust and availability',{'selected':selected,'skill':skill,'candidates':candidates});return selected
    def _make(self,actor,recipient,tid,kind,payload,claimed=None):return crypto.envelope(self._agent(actor)['private_key'],actor,recipient,tid,kind,payload,claimed)
    def _authenticate(self,env):
        if not isinstance(env,dict) or set(env)!= {'body','signature'}:raise NetworkError('Malformed signed envelope')
        b=env['body'];fields={'actor','claimed','recipient','task','kind','payload','nonce','timestamp'}
        if not isinstance(b,dict) or set(b)!=fields or not all(isinstance(b[k],str) and 0<len(b[k])<=128 for k in ('actor','claimed','recipient','task','kind','nonce')) or type(b['timestamp']) not in (float,int) or not math.isfinite(b['timestamp']):raise NetworkError('Malformed message fields')
        a=self._agent(b['actor'])
        if not a or not a['enabled'] or not crypto.valid(a['public_key'],b,env['signature']):raise NetworkError('Invalid signature or disabled identity')
        if abs(now()-b['timestamp'])>300:raise NetworkError('Expired message timestamp')
        if self.db.execute('SELECT 1 FROM messages WHERE nonce=?',(b['nonce'],)).fetchone():raise NetworkError('Replay rejected: nonce already used')
        # Consume authenticated nonces even when the subsequent authorization fails.
        self.db.execute('INSERT INTO messages VALUES(?,?,?,?,?)',(b['nonce'],b['task'],b['actor'],jd(b),env['signature']))
        if b['actor']!=b['claimed']:raise NetworkError('Authenticated signer cannot claim another agent identity')
        return b,a
    def _deliver(self,env):
        b,a=self._authenticate(env);kind=b['kind'];tid=b['task'];target=self._agent(b['recipient'])
        if self._halted():raise NetworkError('Network halted')
        if not target or not target['enabled'] or SCOPE.get(kind) not in jl(a['scopes']):raise NetworkError('Permission or recipient denied')
        t=self._task(tid)
        if not t:raise NetworkError('No verified task exists')
        participants=jl(t['participants'])
        if b['actor'] not in participants or b['recipient'] not in participants:raise NetworkError('Both sender and recipient must belong to task')
        if kind=='review':return self._review(b,a,t)
        self._check_live(tid)
        if kind=='inventory' and target['skill']!='planning' or kind=='plan' and target['skill']!='verification' or kind=='verdict' and target['skill']!='inventory':raise NetworkError('Message recipient role mismatch')
        self._event('message',b['actor'],tid,f'Signed {kind} delivered to {b["recipient"]}',{'nonce':b['nonce'],'payload_hash':crypto.digest(b['payload']),'signature_verified':True});return b['payload']
    def send_external(self,env):
        with self.lock,self.db:
            try:return {'accepted':True,'result':self._deliver(env)}
            except (NetworkError,Cancelled) as e:
                self._event('rejected','unknown',None,str(e));return {'accepted':False,'reason':str(e)}
    def _review(self,b,a,t):
        subject=self._agent(b['recipient']);payload=b['payload']
        if t['status']!='verified':raise NetworkError('Review requires a verified completed task')
        if a['id']==subject['id'] or a['owner']==subject['owner']:raise NetworkError('Self or same-owner review denied')
        if not isinstance(payload,dict) or type(payload.get('rating')) is not int or not 1<=payload['rating']<=5:raise NetworkError('Invalid rating')
        for aid in (a['id'],subject['id']):
            if not self.db.execute('SELECT 1 FROM receipts WHERE task_id=? AND agent_id=?',(t['id'],aid)).fetchone():raise NetworkError('Reviewer and subject need a verified contribution receipt')
        # Reviews are testimonial only. Trust cannot be bought through stars.
        inserted=self.db.execute('INSERT INTO reviews VALUES(?,?,?,?,?) ON CONFLICT(task_id,reviewer,subject) DO NOTHING',(t['id'],a['id'],subject['id'],payload['rating'],b['nonce']))
        if inserted.rowcount!=1:raise NetworkError('Duplicate review denied')
        self._event('review',a['id'],t['id'],f'Verified peer review for {subject["id"]}',{'rating':payload['rating'],'score_effect':0});return {'accepted':True,'score_effect':0}
    def _receipt(self,tid,agent,stage,artifact,attester):
        body={'id':uuid.uuid4().hex[:12],'task_id':tid,'agent':agent,'stage':stage,'artifact_hash':crypto.digest(artifact),'attester':attester,'verdict':'verified','created':now()};signature=crypto.sign(self._agent(attester)['private_key'],body)
        if agent==attester or not crypto.valid(self._agent(attester)['public_key'],body,signature):raise NetworkError('Independent attestation required')
        self.db.execute('INSERT INTO receipts VALUES(?,?,?,?,?,?,?)',(body['id'],tid,agent,stage,jd(body),signature,jd(artifact)))
        self.db.execute('UPDATE agents SET verified_tasks=verified_tasks+1 WHERE id=?',(agent,));self._score(agent,8,'Independent proof of contribution accepted',tid);self._event('receipt',agent,tid,f'{stage} proof signed by {attester}',body)
    def _reconcile_interrupted(self):
        # Caller owns lock and transaction. Never restart an abandoned task.
        for t in self.db.execute("SELECT id FROM tasks WHERE status='running'").fetchall():
            if t['id'] not in self.workers:
                self.db.execute("UPDATE tasks SET status='cancelled',error='Worker interrupted; submit a new task' WHERE id=?",(t['id'],))
                self._event('control','supervisor',t['id'],'Interrupted task cancelled after storage recovery')
    def start(self,data=None,mode='normal'):
        d=validate_input(self.sample if data is None else data)
        if mode not in ('normal','bad_work'):raise NetworkError('Unknown task mode')
        with self.lock:
            with self.db:
                self._reconcile_interrupted()
                if self._halted():raise NetworkError('Resume the network before submitting a task')
                if self.db.execute("SELECT 1 FROM tasks WHERE status='running'").fetchone():raise NetworkError('A task is already running')
                tid=uuid.uuid4().hex[:10];self.db.execute('INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,?,?)',(tid,d['name'],now(),'running',mode,jd(d),'[]','[]',None,None));self._event('task','operator',tid,'Scheduling task submitted',{'mode':mode,'dataset_hash':crypto.digest(d)})
            worker=threading.Thread(target=self._run,args=(tid,d,mode),daemon=True);self.workers[tid]=worker;worker.start();return tid
    def _agent_tool(self,tid,aid,name,args,cancel=lambda:False):
        with self.lock:self._check_live(tid)
        result,meta=self.runtime.invoke(name,args,agent=aid,cancel=cancel)
        with self.lock,self.db:
            self._check_live(tid);self._step(tid,'mcp',aid,f'{name} via MCP SDK · {meta["mode"]}',meta)
        return result
    def _run(self,tid,data,mode):
        try:
            with self.lock,self.db:
                self._check_live(tid);researcher=self._discover(tid,'supervisor','inventory');planner=self._discover(tid,researcher,'planning',mode=='bad_work',('architect','relay') if mode=='bad_work' else ());self._step(tid,'work',researcher,'Reading room, equipment and time constraints')
            self._pause(tid);inventory=self._agent_tool(tid,researcher,'inventory_scan',{"data":data})
            with self.lock,self.db:
                self._check_live(tid);inventory=self._deliver(self._make(researcher,planner,tid,'inventory',inventory));self._step(tid,'work',researcher,f'Found {inventory["candidate_count"]} eligible room/time pairs',{'candidate_count':inventory['candidate_count']});verifier=self._discover(tid,planner,'verification')
            self._pause(tid)
            def cancelled():
                with self.lock:return tid in self.cancelled or self._halted() or self._task(tid)['status']!='running'
            plan=self._agent_tool(tid,planner,'schedule_optimize',{"data":data,"inventory":inventory},cancelled)
            if mode=='bad_work':
                # Actual adversarial worker returns an invalid assignment as completed.
                plan['assignments'][0]['room']=data['rooms'][-1]['id'];plan['assignments'].append(dict(plan['assignments'][0]));plan['unused_seats']=-1
            with self.lock,self.db:
                self._check_live(tid);plan=self._deliver(self._make(planner,verifier,tid,'plan',plan));self._step(tid,'work',planner,f'Submitted {len(plan["assignments"])} assignments for independent verification',{'nodes':plan['nodes'],'claims_complete':True})
            self._pause(tid);verdict=self._agent_tool(tid,verifier,'verify_schedule',{"data":data,"plan":plan})
            with self.lock,self.db:
                self._check_live(tid);verdict=self._deliver(self._make(verifier,researcher,tid,'verdict',verdict));self._step(tid,'verification',verifier,'Plan accepted' if verdict['valid'] else 'Plan rejected and quarantined',verdict)
                if not verdict['valid']:
                    self._incident('bad_work',planner,'Submitted a schedule with false completion and invalid constraints','Quarantined invalid output; no receipt issued. '+ '; '.join(verdict['errors'][:3]),-20,tid)
                    self._step(tid,'recovery',researcher,'Searching for a replacement planner after verification failure',{'rejected_output_hash':crypto.digest(plan),'violations':verdict['errors']});planner=self._discover(tid,researcher,'planning',False,(planner,));inventory=self._deliver(self._make(researcher,planner,tid,'inventory',inventory))
            if not verdict['valid']:
                self._pause(tid);plan=self._agent_tool(tid,planner,'schedule_optimize',{"data":data,"inventory":inventory},cancelled)
                with self.lock,self.db:
                    self._check_live(tid);plan=self._deliver(self._make(planner,verifier,tid,'plan',plan));self._step(tid,'work',planner,'Replacement planner submitted corrected schedule',{'nodes':plan['nodes']})
                self._pause(tid);verdict=self._agent_tool(tid,verifier,'verify_schedule',{"data":data,"plan":plan})
                with self.lock,self.db:
                    self._check_live(tid);verdict=self._deliver(self._make(verifier,researcher,tid,'verdict',verdict));self._step(tid,'verification',verifier,'Replacement plan accepted' if verdict['valid'] else 'Replacement plan rejected',verdict)
            with self.lock,self.db:
                self._check_live(tid)
                # Supervisor checks attested artifacts against original source before issuing receipts.
                if not verdict['valid'] or verify(data,plan)!=verdict or scout(data)!=inventory:raise NetworkError('Final independent checks failed; no result published')
                self._receipt(tid,researcher,'inventory',inventory,verifier);self._receipt(tid,planner,'schedule',plan,verifier);self._receipt(tid,verifier,'verification',verdict,'supervisor')
                result={'plan':plan,'verification':verdict,'planner':planner,'researcher':researcher,'verifier':verifier,'dataset_hash':crypto.digest(data)}
                self.db.execute("UPDATE tasks SET status='verified',result=? WHERE id=?",(jd(result),tid));self._step(tid,'complete','supervisor','Verified schedule published; contribution receipts issued',{'assignments':verdict['scheduled'],'checks':verdict['checks']})
                self._deliver(self._make(verifier,planner,tid,'review',{'rating':5,'note':'Schedule passed independent source checks'}))
        except DatabaseUnavailable:
            # Do not publish partial results or replay commands after an ambiguous commit.
            logging.getLogger(__name__).warning('Worker interrupted by storage outage; next state request reconciles task')
        except (Cancelled,NoSolution,NetworkError) as e:
            with self.lock,self.db:
                if self._task(tid)['status']=='running':self.db.execute('UPDATE tasks SET status=?,error=? WHERE id=?',('cancelled' if isinstance(e,Cancelled) else 'failed',str(e),tid));self._event('task','supervisor',tid,str(e))
        except Exception as e:
            with self.lock,self.db:
                if self._task(tid)['status']=='running':self.db.execute("UPDATE tasks SET status='failed',error=? WHERE id=?",('Unexpected worker failure',tid));self._event('error','supervisor',tid,f'Worker failure: {type(e).__name__}')
            raise
        finally:
            with self.lock:self.workers.pop(tid,None);self.cancelled.discard(tid)
    def attack(self,kind):
        if kind=='bad_work':return {'task_id':self.start(mode='bad_work'),'status':'running'}
        with self.lock,self.db:
            if self._halted():raise NetworkError('Network is halted')
            if kind=='impersonation':
                original=self._agent('scout')['score'];env=self._make('phantom','guardian','attack-lab','plan',{'claim':'Scout approved this'},claimed='scout')
                try:self._deliver(env)
                except NetworkError as e:result=self._incident(kind,'phantom','Signed as Phantom while claiming Scout identity',str(e),-12)
                else:result=self._incident(kind,'phantom','Impersonation','Unexpected acceptance',0,blocked=False)
                # Second independent forgery: attacker alters authenticated actor field.
                forged=self._make('phantom','guardian','attack-lab','plan',{'claim':'Forged signature'});forged['body']['actor']='scout';forged['body']['claimed']='scout'
                try:self._deliver(forged)
                except NetworkError as e:self._event('rejected','unknown',None,f'Forged Scout signature rejected: {e}',{'victim_score_unchanged':self._agent('scout')['score']==original})
                return {'incidents':[result],'victim_score_unchanged':self._agent('scout')['score']==original}
            if kind=='fake_reviews':
                # Authentic signed solicitation establishes attribution; innocent targets are not penalized.
                solicitation={'actor':'phantom','action':'solicit_fake_reviews','beneficiary':'phantom','nonce':uuid.uuid4().hex};sig=crypto.sign(self._agent('phantom')['private_key'],solicitation)
                if not crypto.valid(self._agent('phantom')['public_key'],solicitation,sig):raise NetworkError('Invalid solicitation')
                self._event('attack','phantom',None,'Authenticated request for fabricated reviews',{'proof':solicitation,'signature':sig});before=self._agent('phantom')['score'];incidents=[]
                verified=self.db.execute("SELECT id FROM tasks WHERE status='verified' ORDER BY created DESC LIMIT 1").fetchone();tid=verified['id'] if verified else 'fabricated-task'
                for aid in ('echo-1','echo-2','echo-3'):
                    env=self._make(aid,'phantom',tid,'review',{'rating':5,'note':'Fabricated 5-star endorsement'})
                    try:self._deliver(env)
                    except NetworkError as e:incidents.append(self._incident(kind,aid,'Submitted 5-star review without verified contribution',str(e),-8,tid))
                    else:incidents.append(self._incident(kind,aid,'Fabricated review','Unexpected acceptance',0,tid,False))
                incidents.append(self._incident(kind,'phantom','Solicited three fabricated reviews using extra accounts','Verified solicitation; no reputation gain from unearned reviews',-10,tid,all(i['blocked'] for i in incidents)))
                return {'incidents':incidents,'beneficiary_before':before,'beneficiary_after':self._agent('phantom')['score']}
            raise NetworkError('Unknown attack')
    def stop(self):
        with self.lock,self.db:
            self.db.execute("UPDATE settings SET value='1' WHERE key='halted'")
            for t in self.db.execute("SELECT id FROM tasks WHERE status='running'").fetchall():
                self.cancelled.add(t['id']);self.db.execute("UPDATE tasks SET status='cancelled',error='Emergency stop' WHERE id=?",(t['id'],));self._event('control','operator',t['id'],'Running task cancelled; late output discarded')
            self._event('control','operator',None,'Emergency stop: new tasks, messages and workers blocked')
    def resume(self):
        with self.lock,self.db:self.db.execute("UPDATE settings SET value='0' WHERE key='halted'");self._event('control','operator',None,'Network resumed; cancelled jobs are not restarted')
    def set_agent(self,aid,enabled):
        with self.lock,self.db:
            if not self._agent(aid) or aid=='supervisor':raise NetworkError('Unknown or protected identity')
            self.db.execute('UPDATE agents SET enabled=? WHERE id=?',(int(enabled),aid));self._event('control','operator',None,f'{aid} '+('enabled' if enabled else 'disabled'))
            if not enabled:
                for t in self.db.execute("SELECT * FROM tasks WHERE status='running'").fetchall():
                    if aid in jl(t['participants']):self.cancelled.add(t['id']);self.db.execute("UPDATE tasks SET status='cancelled',error=? WHERE id=?",(f'Agent {aid} disabled',t['id']));self._event('control','operator',t['id'],'Task cancelled because participant disabled')
    def audit_valid(self):
        with self.lock:
            prev='0'*64
            for r in self.db.execute('SELECT * FROM events ORDER BY id'):
                b={k:jl(r[k]) if k=='detail' else r[k] for k in ('created','kind','actor','task_id','message','detail','prev_hash')}
                if r['prev_hash']!=prev or crypto.digest(b)!=r['hash']:return False
                prev=r['hash']
            return True
    def snapshot(self):
        with self.lock,self.db:
            self._reconcile_interrupted()
            agents=[self._public(a) for a in self.db.execute("SELECT * FROM agents WHERE id!='supervisor' ORDER BY adversarial,CASE id WHEN 'scout' THEN 0 WHEN 'architect' THEN 1 WHEN 'guardian' THEN 2 WHEN 'relay' THEN 3 ELSE 4 END,id")];tasks=[self._task_public(t) for t in self.db.execute('SELECT * FROM tasks ORDER BY created DESC LIMIT 20')];incidents=[dict(r) for r in self.db.execute('SELECT * FROM incidents ORDER BY created DESC LIMIT 100')];events=[{**dict(e),'detail':jl(e['detail'])} for e in self.db.execute('SELECT * FROM events ORDER BY id DESC LIMIT 150')];receipts=[{**dict(r),'body':jl(r['body']),'artifact':jl(r['artifact']),'public_key':self._agent(jl(r['body'])['attester'])['public_key'],'integrity':crypto.valid(self._agent(jl(r['body'])['attester'])['public_key'],jl(r['body']),r['signature']) and crypto.digest(jl(r['artifact']))==jl(r['body'])['artifact_hash']} for r in self.db.execute('SELECT * FROM receipts ORDER BY id DESC LIMIT 100')]
            return {'agents':agents,'tasks':tasks,'incidents':incidents,'events':events,'receipts':receipts,'halted':self._halted(),'audit_valid':self.audit_valid(),'stats':{'agents':len([a for a in agents if not a['adversarial'] and a['enabled']]),'verified_tasks':self.db.execute("SELECT COUNT(*) FROM tasks WHERE status='verified'").fetchone()[0],'blocked':self.db.execute('SELECT COUNT(*) FROM incidents WHERE blocked=1').fetchone()[0],'receipts':self.db.execute('SELECT COUNT(*) FROM receipts').fetchone()[0]},'sample':self.sample,'database':self.database_kind,'groq_configured':self.runtime.configured,'model':self.runtime.model}
    def wait(self,tid,timeout=10):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            with self.lock:
                t=self._task_public(self._task(tid))
                if t['status']!='running':return t
            time.sleep(.01)
        raise TimeoutError(tid)
