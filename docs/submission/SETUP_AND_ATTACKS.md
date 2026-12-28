# ProofMesh — Judge setup and attack instructions

Official Problem 2, Dumroo Hackathon 2026. The submitted working code is the developer's GitHub repository (use its final main branch, not an old ZIP): https://github.com/SRCarlo/ProofMesh

## Option A: Live demonstration (recommended)
1. Open https://proof-mesh-eosin.vercel.app/
2. Enter the private demo access code supplied separately for judging; click Connect.
3. Confirm Network online, Neon PostgreSQL, and Groq configured. If Render is asleep, open https://proofmesh-api-xhsn.onrender.com/health and wait for the service to respond, then refresh. Groq usage is quota-limited; a fallback is labeled in the task timeline.
4. If the network is halted, click Resume. Complete one task before running fake reviews. Use the existing synthetic dataset; do not add real data.
5. Overview > Run live task. Under Tasks, inspect discovery candidates, selected participants, MCP stages, verified output, and result. The sample schedules six sessions.
6. Agents > Trust passport. Inspect the owner, public key, capabilities, permissions and reputation. Disable/enable a non-system agent to exercise operator permissions. Re-enable before other tests.
7. Security lab > Identity spoofing > Run attack: Phantom attempts to claim Scout's identity, and the signed envelope is rejected; inspect incident and before/after score.
8. Security lab > Collusive reviews > Run attack: three synthetic extra accounts submit unearned endorsements; inspect rejection and reputation changes.
9. Security lab > Poisoned work > Run attack: malicious planner submits an invalid schedule; open Tasks to follow rejection, replacement discovery and successful verification. Return to Security lab for incident evidence.
10. Proof receipts: inspect an independently signed artifact. Audit trail: verify audit status and export evidence JSON.
11. MCP console: call the read-only `network_state` tool, and inspect the tool list. This is a real MCP SDK interface, with authenticated Streamable HTTP endpoint at backend /mcp.
12. Start a new task, immediately click Emergency stop, verify cancellation and absence of new proof for the cancelled task, then Resume. Cancelled jobs do not restart.

Reputation is persistent and bounded 0–100, so live scores may differ from the fresh baseline in ATTACK_REPORT.md. Use one active task at a time. All scenarios operate on synthetic accounts and synthetic data only.

## Option B: Run from source (Windows / VS Code, no Docker or Ollama)

Prerequisites: Git, Node.js >=20.9 (22 LTS recommended), Python 3.11 or 3.12 recommended. The developer also successfully ran the local version on Python 3.14 using pg8000.

```powershell
git clone https://github.com/SRCarlo/ProofMesh.git
cd ProofMesh
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn proofmesh.app:app --env-file .env --port 8000
```

Without a DATABASE_URL or GROQ_API_KEY, the app uses SQLite and deterministic fallback. For Neon/Groq, configure backend/.env locally with your own credentials; do not commit it. The live deployment uses the pg8000 pure Python driver with certificate/hostname verification. Set PROOFMESH_OPERATOR_TOKEN to a random value; use the same value in frontend/.env.local as BACKEND_TOKEN. You can leave both empty for local-only demo, never for the public raw backend.

In a second terminal:
```powershell
cd frontend
Copy-Item .env.local.example .env.local
npm ci
npm run dev
```

Open http://localhost:3000. Backend docs http://127.0.0.1:8000/docs. Follow the same attack instructions as Option A.

### Reproducible automated evidence
From backend:
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m proofmesh.demo --json evidence.json
```
From frontend:
```powershell
npm run typecheck
npm run build
```

An optional live PostgreSQL test uses PROOFMESH_TEST_DATABASE_URL with a disposable Neon test database, not production. Archived pre-deployment test results are included; rerun on the current GitHub revision. Export fresh live evidence from Audit trail before submission, if possible.

## Hosting notes
Render backend root: backend; build: pip install -r requirements.txt; start: uvicorn proofmesh.app:app --host 0.0.0.0 --port $PORT --workers 1. Free instance sleeps; Neon persists data. Vercel frontend root: frontend; install: npm ci; build: npm run build. Server-only BACKEND_URL, BACKEND_TOKEN, DEMO_ACCESS_CODE configured at Vercel; DATABASE_URL, GROQ_API_KEY and PROOFMESH_OPERATOR_TOKEN at Render. Do not publish these values. This is an intentionally single-worker synthetic hackathon sandbox.
