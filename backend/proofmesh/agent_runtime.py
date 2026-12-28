"""Groq tool-choice adapter + actual MCP Python SDK tools.
The model requests an allowlisted tool; server controls data, permissions and results.
No untrusted model output can change signatures, scores, scheduling or verification.
"""
import asyncio,contextvars,json,os,time
import httpx
from mcp.server.fastmcp import FastMCP
from .planning import scout,solve,verify,validate_input,Cancelled,NoSolution
_cancel=contextvars.ContextVar('cancel',default=lambda:False)
role_tools=FastMCP('ProofMesh role tools')
@role_tools.tool()
def inventory_scan(data:dict)->dict:
    """Scan synthetic room/time/equipment constraints."""
    return scout(validate_input(data))
@role_tools.tool()
def schedule_optimize(data:dict,inventory:dict)->dict:
    """Optimize a conflict-free synthetic campus schedule."""
    return solve(validate_input(data),inventory,_cancel.get())
@role_tools.tool()
def verify_schedule(data:dict,plan:dict)->dict:
    """Independently check schedule against original constraints."""
    return verify(validate_input(data),plan)
DESCRIPTIONS={'inventory_scan':'Find room/time candidates that meet event requirements','schedule_optimize':'Find a conflict-free schedule minimizing unused seats','verify_schedule':'Independently verify the schedule; reject any invalid work'}
class AgentRuntime:
    def __init__(self,key=None,model=None,transport=None):
        self.key=os.getenv('GROQ_API_KEY','') if key is None else key;self.model=model or os.getenv('GROQ_MODEL','openai/gpt-oss-20b');self.configured=bool(self.key);self.transport=transport;self.cooldown_until=0.0
    def _select(self,name,args,agent,cancel=lambda:False):
        if not self.configured:return {'mode':'deterministic fallback','tool':name,'reason':'No Groq key configured; verified local tool used'}
        if time.monotonic()<self.cooldown_until:return {'mode':'deterministic fallback','tool':name,'reason':'Groq temporary cooldown; verified local tool used'}
        data=args['data'];summary={'event':data['name'],'session_count':len(data['sessions']),'room_count':len(data['rooms']),'slot_count':len(data['slots']),'agent':agent,'goal':DESCRIPTIONS[name]}
        # No private keys, credentials, identity metadata or real personal data transmitted.
        body={'model':self.model,'temperature':0.1,'max_completion_tokens':350,'messages':[{'role':'system','content':'You are a synthetic event planning agent. Select the only allowed tool for your assigned task. Give one short public decision justification in the reason argument. Never request external actions or sensitive data.'},{'role':'user','content':json.dumps(summary)}],'tools':[{'type':'function','function':{'name':name,'description':DESCRIPTIONS[name],'parameters':{'type':'object','properties':{'reason':{'type':'string','description':'Brief public justification (one sentence)'}},'required':['reason'],'additionalProperties':False}}}],'tool_choice':{'type':'function','function':{'name':name}}}
        try:
            with httpx.Client(timeout=httpx.Timeout(12,connect=5),transport=self.transport) as c:
                for attempt in range(2):
                    if cancel():raise Cancelled('Task stopped')
                    try:
                        r=c.post('https://api.groq.com/openai/v1/chat/completions',headers={'Authorization':'Bearer '+self.key,'Content-Type':'application/json'},json=body)
                    except (httpx.TimeoutException,httpx.TransportError):
                        self.cooldown_until=time.monotonic()+15
                        raise
                    if r.status_code in (429,502,503,504):
                        try:delay=max(0.25,float(r.headers.get('Retry-After','0.75')))
                        except ValueError:delay=30
                        if not attempt and delay<=2:
                            end=time.monotonic()+delay
                            while time.monotonic()<end:
                                if cancel():raise Cancelled('Task stopped')
                                time.sleep(min(.1,max(0,end-time.monotonic())))
                            continue
                        self.cooldown_until=time.monotonic()+max(15,min(delay,600))
                    r.raise_for_status()
                    m=r.json()['choices'][0]['message']['tool_calls'][0]['function']
                    break
            if m['name']!=name:raise ValueError('Unallowed tool')
            reason=json.loads(m['arguments']).get('reason');
            if not isinstance(reason,str) or not reason.strip():raise ValueError('Missing decision reason')
            return {'mode':'Groq tool call','tool':name,'model':self.model,'reason':reason[:280]}
        except (httpx.HTTPError,KeyError,IndexError,TypeError,ValueError) as e:
            # Do not print errors that could contain secret headers or URLs.
            return {'mode':'deterministic fallback','tool':name,'reason':'Groq unavailable or invalid tool request ('+type(e).__name__+'); safe permitted tool used'}
    def invoke(self,name,args,agent,cancel=lambda:False):
        if name not in DESCRIPTIONS:raise ValueError('Unknown role tool')
        # The orchestrator assigns one tool per role; the model cannot override role, task or arguments.
        if cancel():raise Cancelled('Task stopped')
        meta=self._select(name,args,agent,cancel)
        if cancel():raise Cancelled('Task stopped')
        token=_cancel.set(cancel)
        try:
            output=asyncio.run(role_tools.call_tool(name,args));raw=output[0].text if isinstance(output,list) else output[1];result=json.loads(raw) if isinstance(raw,str) else raw
            if not isinstance(result,dict):raise ValueError('Invalid MCP response')
            return result,meta
        except Exception as e:
            # FastMCP wraps tool exceptions; restore cancellation/infeasible semantics to caller.
            if cancel():raise Cancelled('Task stopped') from e
            if isinstance(e.__cause__,NoSolution):raise NoSolution(str(e.__cause__)) from e
            raise NoSolution("MCP role tool could not produce a valid artifact") from e
        finally:_cancel.reset(token)
