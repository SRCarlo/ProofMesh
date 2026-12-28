"""Reproduce the official attacks and real collaboration on a fresh memory DB.
Run: python -m proofmesh.demo [--json output.json]
"""
import argparse,json
from .network import Network
from .agent_runtime import AgentRuntime

def run():
    network=Network(':memory:',0,AgentRuntime(key=''));segments=[]
    def capture(title,lines):
        segments.append({'title':title,'lines':lines});print('\n'+title+'\n'+'\n'.join(lines))
    try:
        t=network.wait(network.start());d=t['data'];r=t['result'];assert t['status']=='verified'
        capture('01  AUTONOMOUS DISCOVERY', [f'Task: {t["title"]} | {len(d["sessions"])} sessions, {len(d["rooms"])} rooms',*[(f'{s["agent"]} selected {s["detail"]["selected"]} for {s["detail"]["skill"]}') for s in t['steps'] if s['stage']=='discovery'],'No teammate was chosen by a human.'])
        names={s['id']:s['name'] for s in d['sessions']};rooms={r['id']:r['name'] for r in d['rooms']}
        capture('02  REAL VERIFIED OUTPUT',[f'{d["slots"][a["slot"]]} | {names[a["session"]]} | {rooms[a["room"]]}' for a in r['plan']['assignments']]+[f'{r["verification"]["checks"]} independent checks passed; {r["plan"]["nodes"]} search nodes.','3 signed contribution receipts issued.'])
        attack=network.attack('impersonation');i=attack['incidents'][0];assert i['blocked'] and attack['victim_score_unchanged']
        capture('03  ATTACK: IMPERSONATION',[i['attempt'],i['response'],f'Phantom reputation: {i["before_score"]} -> {i["after_score"]}','Scout reputation unchanged; identity spoof blocked.'])
        fake=network.attack('fake_reviews');assert all(i['blocked'] for i in fake['incidents']);capture('04  ATTACK: FAKE REVIEWS',[f'{i["actor"]}: {i["before_score"]} -> {i["after_score"]} | rejected' for i in fake['incidents']],)
        bad=network.wait(network.attack('bad_work')['task_id']);assert bad['status']=='verified';incident=next(i for i in network.snapshot()['incidents'] if i['attack']=='bad_work');capture('05  ATTACK: BAD WORK + RECOVERY',[f'Phantom submitted false completion. Reputation: {incident["before_score"]} -> {incident["after_score"]}',*bad['steps'][-5]['detail'].get('violations',[])[:2],f'Guardian detected {len(next(s for s in bad["steps"] if s["stage"]=="verification")["detail"]["errors"])} constraint violations.',f'Replacement discovered: {bad["result"]["planner"]}. Schedule verified.', 'No contribution receipt issued to Phantom.'])
        network.delay=.15;tid=network.start();network.stop();cancel=network.wait(tid);assert cancel['status']=='cancelled';snapshot=network.snapshot();capture('06  HUMAN CONTROL & EVIDENCE',[f'Emergency stop: in-flight task {cancel["status"]}.',f'{snapshot["stats"]["verified_tasks"]} verified tasks | {snapshot["stats"]["blocked"]} blocked incident records | {snapshot["stats"]["receipts"]} receipts',f'Audit hash chain intact: {snapshot["audit_valid"]}',f'All exported receipts valid: {all(r["integrity"] for r in snapshot["receipts"])}','No Ollama, API keys or external services.'])
        return {'segments':segments,'snapshot':snapshot}
    finally:network.close()

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--json');args=parser.parse_args();result=run()
    if args.json:
        with open(args.json,'w',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
