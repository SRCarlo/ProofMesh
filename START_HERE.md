# ProofMesh — complete reliability edition

This ZIP includes the full project, not just changed files. No actual .env, .env.local, private credentials, .git, node_modules, Python virtual environment, database or deployment build caches are included.

## Restore the existing Windows repository safely

1. Back up existing backend/.env and frontend/.env.local securely (if present). Do not share these files.
2. Download the ZIP and extract it to a separate empty location, not over your only project copy.
3. It contains a complete ProofMesh-Pro folder. If updating the existing Git repository, merge the full extracted folder contents into D:\CYBER\Hackathon\ProofMesh-Pro. Keep the existing .git and any existing private environment files. Do NOT delete the repository, use robocopy /MIR, git clean, or overwrite your environment files.
4. In VS Code terminal from the existing project root, verify backend/proofmesh/crypto.py, planning.py, __init__.py, and all three test modules exist. Verify frontend/app/globals.css, layout.tsx, page.tsx, and the API proxy route.
5. If environment files are absent, make them from the examples. Fill your existing values privately. Frontend BACKEND_TOKEN matches backend PROOFMESH_OPERATOR_TOKEN; DEMO_ACCESS_CODE is separate. Keep DATABASE_URL blank for local SQLite testing. Never start two agents/backends on the same Neon database concurrently.

## Local tests in PowerShell

From root:

    cd backend
    if (-not (Test-Path .venv)) { python -m venv .venv }
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest discover -s tests -v

Expected for reference environment: 33 tests collected; 32 passed; optional real Neon test skipped. Tests do not require .env. The skipped test is only for a disposable Neon database, not production.

From root in second terminal:

    cd frontend
    npm ci
    npm run typecheck
    npm run build

For local server on an isolated database, create/test env files first:

    # backend directory (SQLite or disposable database only)
    .\.venv\Scripts\python.exe -m uvicorn proofmesh.app:app --env-file .env --port 8000

    # second terminal, frontend directory
    npm run dev

## Redeploy existing services

Do not create new cloud projects.
- Review git status and staged files, keep credentials excluded.
- Commit the complete source into your existing repo and push main. Do not force-push.
- Render Free: root backend, pip install -r requirements.txt, uvicorn proofmesh.app:app --host 0.0.0.0 --port $PORT --workers 1, health path /health. Retain Python 3.12.10 and existing secret values. Wait for the automatic deployment or manually deploy latest commit.
- Vercel Hobby: root frontend, Next.js, npm ci, npm run build (or framework defaults), existing BACKEND_URL, BACKEND_TOKEN and DEMO_ACCESS_CODE. Wait for production deployment.
- Open https://proofmesh-api-xhsn.onrender.com/health, then https://proof-mesh-eosin.vercel.app/ and enter your existing demo access code.
- Validate all security attacks, agent workflow, proof receipts, MCP tools and emergency stop. Wait for natural idle/cold start and verify the retry UI if time permits.

Full reliability and deployment notes: docs/RELIABILITY_UPDATE.md (its overlay installation instructions are historical; skip those for this complete ZIP). See docs/RELIABILITY_TEST_RESULTS.txt for scope. Historical original release evidence and final submission materials are included in docs/ and docs/submission/. The actual live deployment has not been tested with this new archive. Render can still sleep, exceed free-tier quotas or experience outages; no uptime guarantee.
