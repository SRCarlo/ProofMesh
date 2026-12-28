"""Authenticated FastAPI REST API and standard MCP Streamable HTTP server."""
import os,hmac
from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException,Request,Depends
from fastapi.responses import JSONResponse
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from .network import Network,NetworkError
from .planning import InputError
from .database import DatabaseUnavailable

def create_app(network=None):
    mcp=FastMCP('ProofMesh',stateless_http=True,json_response=True,streamable_http_path='/mcp',transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
    @asynccontextmanager
    async def lifespan(app):
        url=os.getenv('DATABASE_URL') or os.getenv('PROOFMESH_DB','runtime/proofmesh.db')
        if os.getenv('RENDER','').lower()=='true' and (not os.getenv('DATABASE_URL') or not os.getenv('PROOFMESH_OPERATOR_TOKEN')):
            raise RuntimeError('Render requires DATABASE_URL and PROOFMESH_OPERATOR_TOKEN')
        app.state.network=network or Network(url,float(os.getenv('PROOFMESH_DELAY','.65')))
        try:
            async with mcp.session_manager.run():yield
        finally:
            if network is None:app.state.network.close()
    app=FastAPI(title='ProofMesh',version='2.0.0',lifespan=lifespan)
    def n():return app.state.network
    @mcp.tool()
    def discover_agents(skill:str='')->list[dict]:
        """List verified-key agent profiles, optionally filtered by capability."""
        return [a for a in n().snapshot()['agents'] if not skill or a['skill']==skill]
    @mcp.tool()
    def network_state()->dict:
        """Read current health, trust counts and human control status."""
        s=n().snapshot();return {k:s[k] for k in ('stats','halted','audit_valid','database','groq_configured','model')}
    @mcp.tool()
    def create_task(data:dict|None=None)->dict:
        """Start a synthetic scheduling collaboration. Omit data for sample."""
        return {'task_id':n().start(data)}
    @mcp.tool()
    def task_status(task_id:str)->dict:
        """Inspect task status, discovery decisions and verified result."""
        with n().lock:return n()._task_public(n()._task(task_id))
    @mcp.tool()
    def security_attack(kind:str)->dict:
        """Execute the synthetic impersonation, fake_reviews or bad_work test."""
        return n().attack(kind)
    @mcp.tool()
    def control_network(action:str)->dict:
        """Emergency stop or resume; cancelled tasks never restart."""
        if action not in ('stop','resume'):raise ValueError('Unknown control')
        getattr(n(),action)();return {'halted':action=='stop'}
    @mcp.tool()
    def inspect_receipts()->list[dict]:
        """List independently signed contributions and signature integrity."""
        return n().snapshot()['receipts']
    def auth(request:Request):return request.app.state.network
    @app.exception_handler(DatabaseUnavailable)
    async def storage_unavailable(request,exc):
        return JSONResponse({'detail':'Database temporarily unavailable. Refresh to verify the latest state before repeating any command.','code':'DATABASE_UNAVAILABLE'},status_code=503,headers={'Retry-After':'5','Cache-Control':'no-store'})
    @app.exception_handler(NetworkError)
    @app.exception_handler(InputError)
    async def invalid(request,exc):return JSONResponse({'detail':str(exc)},status_code=400)
    @app.middleware('http')
    async def security(request,call_next):
        path=request.url.path
        protected=path.startswith('/api/') or path.startswith('/mcp')
        if protected:
            token=os.getenv('PROOFMESH_OPERATOR_TOKEN','')
            if token and not hmac.compare_digest(request.headers.get('Authorization',''),f'Bearer {token}'):
                return JSONResponse({'detail':'Operator token required'},status_code=401)
            if path.startswith('/api/') and request.method!='GET' and request.headers.get('X-ProofMesh')!='operator':
                return JSONResponse({'detail':'Operator header required'},status_code=403)
        response=await call_next(request)
        response.headers['X-Content-Type-Options']='nosniff';response.headers['Referrer-Policy']='no-referrer'
        if protected:response.headers['Cache-Control']='no-store'
        return response
    @app.get('/')
    def home():return {'service':'ProofMesh','version':'2.0','docs':'/docs','mcp':'/mcp'}
    @app.get('/health')
    def health():return {'status':'ok'}
    @app.get('/api/state')
    def state(n:Network=Depends(auth)):return n.snapshot()
    @app.post('/api/tasks')
    def task(body:dict,n:Network=Depends(auth)):return {'task_id':n.start(body.get('data'))}
    @app.post('/api/attacks/{kind}')
    def attack(kind:str,n:Network=Depends(auth)):return n.attack(kind)
    @app.post('/api/control/{action}')
    def control(action:str,n:Network=Depends(auth)):
        if action not in ('stop','resume'):raise HTTPException(404,'Unknown control')
        getattr(n,action)();return {'halted':action=='stop'}
    @app.post('/api/agents/{agent}/enabled')
    def enabled(agent:str,body:dict,n:Network=Depends(auth)):
        if type(body.get('enabled')) is not bool:raise HTTPException(422,'enabled must be boolean')
        n.set_agent(agent,body['enabled']);return {'enabled':body['enabled']}
    @app.post('/api/messages')
    def messages(body:dict,n:Network=Depends(auth)):return n.send_external(body)
    @app.get('/api/mcp/tools')
    async def tools():return {'tools':[t.model_dump() for t in await mcp.list_tools()]}
    @app.post('/api/mcp/call')
    async def mcp_call(body:dict):
        name=body.get('name');args=body.get('arguments',{})
        if name not in ('discover_agents','network_state','task_status','inspect_receipts') or not isinstance(args,dict):raise HTTPException(400,'Select a read-only MCP tool')
        try:
            result=await mcp.call_tool(name,args)
            return {'result':result}
        except DatabaseUnavailable:raise
        except Exception:raise HTTPException(400,'MCP tool call failed; check arguments')
    app.mount('/',mcp.streamable_http_app())
    return app
app=create_app()
