# ProofMesh reliability update (existing deployment)

This is an overlay for the ProofMesh-Pro project, including the previous frontend HTML/JSON fix. It is not a new project. No Docker, Ollama, paid API or additional service is needed. Do not delete Render, Vercel, Neon or Groq projects.

## Files to replace/add
- backend/proofmesh/database.py: serialized connection, TLS-verified pure-Python pg8000 fallback if psycopg cannot import, bounded startup attempts, reconnect on safe read or transaction boundary; never replay write/commit failures.
- backend/proofmesh/network.py: reconcile interrupted workers and cancel abandoned tasks; do not resume partial work.
- backend/proofmesh/app.py: sanitized JSON 503 storage errors.
- backend/proofmesh/agent_runtime.py: bounded transient retries, timeout fallback, short cooldown for Groq failures, retain permitted MCP tool execution.
- backend/requirements.txt: pg8000 fallback dependency (psycopg retained on Render).
- backend/tests/test_reliability.py: new injected-failure tests.
- frontend/app/page.tsx: bounded backoff, manual retry, stale snapshot indicator, command gating, no polling hidden tabs, separate login/configuration errors.
- frontend/app/api/proxy/[...path]/route.ts: safe JSON errors, bounded upstream timeout, no automatic write retry.

Do not copy or commit real .env files. Your old Render operator token, Vercel demo access code and Neon/Groq credentials stay unchanged. Use the demo access code for the dashboard only. Never share the operator token with judges.

## Windows installation
1. Save the ZIP to Downloads. Close both local servers (Ctrl+C).
2. Open VS Code PowerShell in D:\CYBER\Hackathon\ProofMesh-Pro and inspect git status. Commit or back up your own edits before applying this overlay.
3. Extract to a fresh folder and merge only the supplied source trees:

    $patch = Join-Path $env:TEMP ("proofmesh-reliability-" + [guid]::NewGuid().ToString("N"))
    Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\ProofMesh-Reliability-Update.zip" -DestinationPath $patch
    Copy-Item -Path "$patch\backend\*" -Destination .\backend -Recurse -Force
    Copy-Item -Path "$patch\frontend\*" -Destination .\frontend -Recurse -Force
    Copy-Item -Path "$patch\docs\*" -Destination .\docs -Recurse -Force

4. From backend install and test:

    cd backend
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

Tests use SQLite and mocked failure responses; the optional real PostgreSQL integration test skips without a DISPOSABLE test database URL. Do not run that test against the live hackathon database. To run the local backend with an existing **isolated test environment** (only if its .env uses a disposable database):

    .\.venv\Scripts\python.exe -m uvicorn proofmesh.app:app --env-file .env --port 8000

Your .env might point to the same Neon database as Render. In that case skip the local end-to-end server run and do the build/tests plus post-deploy smoke test, or configure a separate local test environment. Avoid running two ProofMesh backends against the same database concurrently: the network is single-worker and startup cancels unfinished tasks. For local smoke testing use a separate SQLite file or separate disposable Neon database. Stop local backend before live deployment.

5. In a separate terminal, from frontend:

    npm ci
    npm run typecheck
    npm run build
    npm run dev

Confirm frontend local environment points to intended backend. Do not commit environment files.

6. From repo root:
    git status
    git add backend/proofmesh/database.py backend/proofmesh/network.py backend/proofmesh/app.py backend/proofmesh/agent_runtime.py backend/requirements.txt backend/tests/test_reliability.py frontend/app/page.tsx 'frontend/app/api/proxy/[...path]/route.ts' docs/RELIABILITY_UPDATE.md docs/RELIABILITY_AI_LOG.md docs/RELIABILITY_TEST_RESULTS.txt
    git diff --cached --stat
    git commit -m "Improve cold-start and outage recovery"
    git push origin main

If there are unexpected files in the staged list, stop and review.

## Existing Render service (Free)
https://dashboard.render.com/
Service: proofmesh-api, branch main.
Root Directory: backend
Build command: pip install -r requirements.txt
Start command: uvicorn proofmesh.app:app --host 0.0.0.0 --port $PORT --workers 1
Health check: /health
Instance: Free
Environment: keep DATABASE_URL, GROQ_API_KEY, GROQ_MODEL, PROOFMESH_OPERATOR_TOKEN, PYTHON_VERSION (3.12.10), and existing PROOFMESH_DELAY. Never print these values. If automatic deploy is enabled, wait for the new commit. Otherwise Manual Deploy -> Deploy latest commit. Do not restart again during deployment.
The /health endpoint is a liveness probe; authenticated /api/state checks actual database availability. Wait for both to return HTTP 200.

    curl.exe -i --max-time 120 "https://proofmesh-api-xhsn.onrender.com/health"

Optional authenticated health of state, from repo root (local token must match Render):
    $token = ((Get-Content .\backend\.env | Where-Object { $_ -match '^PROOFMESH_OPERATOR_TOKEN=' }) -replace '^PROOFMESH_OPERATOR_TOKEN=', '').Trim()
    $result = Invoke-RestMethod -Uri "https://proofmesh-api-xhsn.onrender.com/api/state" -Headers @{Authorization="Bearer $token"}
    $result | Select-Object database, groq_configured, model
    Remove-Variable token

## Existing Vercel project (Hobby)
https://vercel.com/dashboard
Framework: Next.js
Root Directory: frontend
Install: npm ci (or framework default)
Build: npm run build (or framework default). Do not use next run build.
Output Directory: framework default
Production environment variables: BACKEND_URL=https://proofmesh-api-xhsn.onrender.com ; BACKEND_TOKEN matches Render PROOFMESH_OPERATOR_TOKEN; DEMO_ACCESS_CODE is your separate private judge code.
Do not add NEXT_PUBLIC_ to secrets. Do not set NODE_ENV manually.
Wait for production deployment of the same commit, or use Deployments -> Redeploy on that commit if it has not deployed automatically. No new project required.

## Final live validation
Open https://proof-mesh-eosin.vercel.app/ in a private browser tab. Enter existing demo code. Verify state online, Neon PostgreSQL, Groq configured, three-agent task, all three security attacks, receipts, audit chain, MCP console, emergency stop/resume, responsive phone layout. Clear any unexpected pending tasks before the demo; don't erase real data. If a command times out, inspect tasks/audit first before retrying.
For cold-start test, close app tabs, let service idle naturally for 15+ minutes (assuming no other requests). Open Vercel and wait for automatic backoff/reconnect, or choose Retry now. No external keep-alive service needed. If deadline is near, prioritize normal smoke test and submission.
If connection fails for several minutes, open Render /health and inspect runtime logs and usage status. If /health succeeds but state fails, check Neon status and runtime logs. Do not rotate secrets or delete projects just to fix 502.
If deployment fails, revert this commit using git revert (do not force-push), then push main, or restore the previous successful deployments via dashboards as permitted on your plans. Keep frontend/backend in sync.

## Limits and decisions
Free hosting can still sleep, exhaust resource limits or suffer outages. This update cannot guarantee availability. No live Neon/Groq credentials or hosted deployment admin access were used to validate. PostgreSQL behavior was unit-tested with injected faults; an actual disposable/live smoke test is essential. TLS certificate verification is used for pg8000; use your existing Neon connection string with sslmode=require or stronger. The service remains single-worker; do not increase WEB_CONCURRENCY or run a second instance against the same demo database. No automatic retry for POST commands because the first request may have been committed. Groq's verified local tool fallback remains clearly labeled. Existing proof receipts, signature checks, MCP SDK and audit logic are retained.
