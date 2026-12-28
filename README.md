# ProofMesh — evidence-backed autonomous agent collaboration

Dumroo Hackathon Problem 2. A real synthetic campus scheduling mission, reputation earned through independent cryptographic proof, and a repeatable three-attack security lab. Next.js/TypeScript/Tailwind frontend, FastAPI/Python backend, Groq tool calling, MCP SDK and Neon PostgreSQL. No Docker, no Ollama, no paid API required; hosted free-tier quotas and availability apply.

## Windows / VS Code quick start

Prerequisites: Node.js >=20.9 (22 LTS recommended), Python 3.11–3.12, Git for deployment. VS Code open the **ProofMesh-Pro** directory. Java is not needed. Open two PowerShell terminals.

**Terminal 1 — backend**

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn proofmesh.app:app --env-file .env --port 8000
```

If Python 3.12 is unavailable, use `python -m venv .venv` with installed Python >=3.11. No PowerShell execution-policy changes needed. The sample works immediately in local SQLite fallback. For Groq and Neon, edit backend/.env locally, never commit or send it.

**Terminal 2 — frontend**

```powershell
cd frontend
Copy-Item .env.local.example .env.local
npm ci
npm run dev
```

Open http://localhost:3000. Backend docs: http://127.0.0.1:8000/docs. MCP: http://127.0.0.1:8000/mcp. Run one task, inspect its real output, then run all three attacks from Security lab. Click emergency stop during a live task; resume creates no new jobs automatically.

## Production configuration (free-tier target)

Read [DEPLOYMENT.md](docs/DEPLOYMENT.md) for actual Neon, Groq, Render and Vercel setup. Render uses the backend root and Vercel the frontend root. Set both server-side operator tokens to the same randomly generated value. Neon persists data across Render restarts. Dashboard proxy is server-side; Groq keys, Neon URL, and backend operator token are never sent to the browser.

## Tests

From backend: `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`.
Run the reproducible terminal demo: `.\.venv\Scripts\python.exe -m proofmesh.demo --json evidence.json`.
For live PostgreSQL integration, create a disposable Neon database and set `PROOFMESH_TEST_DATABASE_URL` in your shell. Do not run tests against shared production data.
From frontend: `npm ci`, `npm run typecheck`, `npm run build`.

## Submission materials

- [One-page report](docs/ONE_PAGE_REPORT.md)
- [Architecture and rubric mapping](docs/ARCHITECTURE.md)
- [Threat model](docs/THREAT_MODEL.md)
- [AI log](docs/AI_LOG.md)
- [Demo script](docs/DEMO_SCRIPT.md), actual deterministic demo transcript and JSON evidence
- Test results and frontend build logs (environment verification)

Implementation is a hackathon sandbox, not production-grade multi-tenant identity infrastructure. The Groq model selects the role-scoped MCP tool and public justification; actual scheduling, signatures and reputation are deterministic. The central operator generates and stores agent keys; this is not a decentralized identity system. See known limitations in the report.

## Repository layout

```
backend/         FastAPI, real MCP server/role tools, agent engine, SQL migrations, tests
frontend/        Next.js app, responsive Tailwind UI, server-side API proxy
docs/            design, threat model, AI log, deployment and demo evidence
render.yaml      Render Blueprint
```

Verified locally: backend 25 passed, one optional Neon test skipped; Next production build and type checking passed; Playwright checked local production UI flow and screen widths 1440, 768, 390, 320. See docs/screenshots, docs/ui-test-results.txt and docs/demo.mp4 (real local UI walkthrough, no narration). Cloud service deployment and live Groq/Neon still require provider credentials.
