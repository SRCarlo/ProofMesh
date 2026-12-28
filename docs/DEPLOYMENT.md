# Deploy without Docker (Windows + GitHub)

Free plans are quota-limited and can change; select free plans explicitly, do not enable billing. Render free services can sleep; Neon free usage is limited; Groq limits vary by model. Check actual provider dashboards before submission.

## 1. Neon PostgreSQL
1. Sign in at https://console.neon.tech/ and create a free project in a nearby region.
2. Create database `proofmesh` and use the connection string shown in Connect. Use a direct or pooled PostgreSQL URI with TLS (`sslmode=require`).
3. Put the URI in backend/.env as DATABASE_URL or Render's secret environment field. Don't paste secrets into chat. First startup runs the idempotent schema migration; no manual SQL required.
4. For the optional integration test, create a separate disposable branch/database and set PROOFMESH_TEST_DATABASE_URL to that URI.

## 2. Groq
1. Sign in to https://console.groq.com/keys and create an API key.
2. GROQ_API_KEY = that key. GROQ_MODEL defaults to openai/gpt-oss-20b; check https://console.groq.com/docs/models for model availability and tool support. Change the environment variable if necessary.
3. If rate-limited, unavailable, missing key, or invalid tool request, ProofMesh logs "deterministic fallback" and still verifies actual work. Groq receives only synthetic task summaries, not keys or real patient/person data.
4. Generate a separate operator token in PowerShell:
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`
   Save it in a local password manager; use the identical value in Render and Vercel.

## 3. GitHub
Initialize and push the extracted root (including render.yaml) to a GitHub repo. Use a private repo until you're ready to submit. Confirm `git status` never lists .env or .env.local.
```powershell
git init
git add .
git commit -m "ProofMesh hackathon submission"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

## 4. Render (backend)
At https://dashboard.render.com/ create a Blueprint from your GitHub repo (render.yaml), or New Web Service manually:
- Root Directory: backend
- Language: Python
- Plan: Free
- Build Command: pip install -r requirements.txt
- Start Command: uvicorn proofmesh.app:app --host 0.0.0.0 --port $PORT --workers 1
- Health Check: /health

Environment variables (private):
- DATABASE_URL = Neon connection URI (required for durable deployment)
- GROQ_API_KEY = key (optional fallback)
- GROQ_MODEL = openai/gpt-oss-20b
- PROOFMESH_OPERATOR_TOKEN = random token
- PYTHON_VERSION = 3.12.10

Single worker is intentional because this demo synchronizes state and task ownership in one process. Do not scale horizontally. After deployment, open https://YOUR-RENDER-SERVICE.onrender.com/health and confirm {"status":"ok"}. Read logs if migration fails. API requires the operator bearer token; /health is public.

## 5. Vercel (frontend)
At https://vercel.com/new import the SAME GitHub repo:
- Framework: Next.js
- Root Directory: frontend
- Build Command: default (npm run build)
- Install Command: npm ci
- Environment variables (server-only, never use NEXT_PUBLIC_):
  BACKEND_URL = https://YOUR-RENDER-SERVICE.onrender.com
  BACKEND_TOKEN = exact token from Render
  DEMO_ACCESS_CODE = a separate random access code (recommended). Share code privately with judges, not in Git.

Deploy. Open the Vercel URL; if access gate appears, enter demo code. Run sample and all attacks. Check database label says Neon PostgreSQL, Groq configured, and each MCP stage says Groq tool call rather than fallback. If Vercel cannot reach Render, open /health to wake it and retry. Use logs for debugging; don't expose secrets.

Optional: leaving DEMO_ACCESS_CODE empty intentionally makes the synthetic demo shared by anyone with the URL. Do not use with real data. Protect the raw backend regardless. Use a demo-only Neon database.

## 6. MCP external client (optional)
Endpoint: https://YOUR-RENDER-SERVICE.onrender.com/mcp
Transport: Streamable HTTP; Authorization: Bearer YOUR_OPERATOR_TOKEN. Standard MCP initialize, tools/list and tools/call supported. Never publish token or share with unauthorized clients. MCP console in web UI exposes only read-only calls; operator REST buttons handle changes.

## Final acceptance checklist
- Vercel opens on desktop and phone, no overflow, API reachable.
- Neon label appears and results persist after Render restart.
- Run task: 3 distinct agents selected; 6 valid assignments; signed proofs.
- Groq tool call stage labels present (or explicitly disclose fallback).
- Run all attacks; reputation changes and recovery displayed.
- Emergency stop cancels active task, resume doesn't restart it.
- Export evidence JSON, record demo video, submit repo and URLs.
- Do not include dotenv files, keys or tokens.

References: https://render.com/docs/deploy-fastapi ; https://vercel.com/docs/monorepos ; https://neon.com/docs ; https://console.groq.com/docs ; https://modelcontextprotocol.io/
