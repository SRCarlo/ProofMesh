import {NextRequest,NextResponse} from "next/server";
export const dynamic="force-dynamic";
type Context={params:Promise<{path:string[]}>};
const read=/^(state|mcp\/tools)$/;
const write=/^(tasks|attacks\/(impersonation|fake_reviews|bad_work)|control\/(stop|resume)|agents\/[a-z0-9-]+\/enabled|mcp\/call)$/;
async function proxy(req:NextRequest,context:Context){
  const path=(await context.params).path.join("/");
  if(!(req.method==="GET"?read:write).test(path))return NextResponse.json({detail:"Unknown endpoint"},{status:404});
  if(req.method==="POST"){
    const origin=req.headers.get("origin");
    if(origin && new URL(origin).host!==req.headers.get("host"))return NextResponse.json({detail:"Cross-origin command denied"},{status:403});
    if(!req.headers.get("content-type")?.startsWith("application/json"))return NextResponse.json({detail:"JSON body required"},{status:415});
  }
  const code=process.env.DEMO_ACCESS_CODE;
  if(code && req.headers.get("x-demo-code")!==code)return NextResponse.json({detail:"Demo access code required"},{status:401});
  const base=process.env.BACKEND_URL||"http://127.0.0.1:8000";
  try{
    const headers:Record<string,string>={"Content-Type":"application/json","X-ProofMesh":"operator"};
    if(process.env.BACKEND_TOKEN)headers.Authorization="Bearer "+process.env.BACKEND_TOKEN;
    const body=req.method==="POST"?await req.text():undefined;
    if(body && body.length>100000)return NextResponse.json({detail:"Request too large"},{status:413});
    const response=await fetch(base.replace(/\/$/,"")+"/api/"+path,{method:req.method,headers,body,cache:"no-store",signal:AbortSignal.timeout(55000)});
    return new NextResponse(await response.text(),{status:response.status,headers:{"Content-Type":"application/json","Cache-Control":"no-store"}});
  }catch{return NextResponse.json({detail:"Backend unavailable or waking up. Check BACKEND_URL and Render logs, then retry."},{status:503});}
}
export const GET=proxy;export const POST=proxy;
