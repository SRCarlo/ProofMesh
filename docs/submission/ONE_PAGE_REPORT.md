# ProofMesh | Dumroo Hackathon 2026 — Problem 2

**Design and originality.** ProofMesh is an evidence-backed AI-agent network. Scout autonomously discovers resources; Architect creates a conflict-free campus schedule; Guardian independently verifies output. Profiles show owner, capability, public identity and scoped permissions. Discovery ranks capability, reputation and key possession, excludes unavailable agents, and recruits a replacement after invalid work. Ed25519 signatures bind identity, time, nonce and message; verified contribution earns +8 reputation, not star ratings. Signed proof-of-contribution receipts and hash-linked audit records are the bonus feature, inspired by the need to distinguish demonstrated work from self-reported trust. Operators see decisions, disable agents and emergency-stop tasks.

**Results (fresh reproducible local test).** 6 sessions scheduled and 43 independent checks. Normal and recovery missions produced 6 valid signed receipts; all six incident records were blocked. Emergency stop cancelled an in-flight task with no late receipt; audit chain remained valid.

| Attack | Attempt, response and reputation effect |
|---|---|
| Impersonation | Phantom claims Scout; signature and claim checks reject the message. Phantom 50 to 38; Scout unchanged. |
| Fake reviews | Three extra accounts endorse Phantom without verified work. All rejected; Phantom 38 to 28; Echo accounts 50 to 42 each. |
| Bad work | Phantom returns invalid schedule as done; Guardian rejects eight violations and recruits Architect. Phantom 28 to 8; no malicious receipt. |

**What we left out and why.** Central operator controls identities, no distributed PKI or external audit anchoring; single worker and synthetic dataset keep the 24-hour scope reproducible. Groq selects authorized role tools and gives a public reason; deterministic code does optimization and independent checking. No real-world actions. Free-host cold starts and quotas apply. Recorded demo is the local fallback; developer reported successful hosted feature tests; live scores vary with persistence.

**AI log.** ChatGPT helped write architecture/code/tests/docs/voice-over. AI-proposed initial Psycopg DLL was blocked by Windows; replaced with pure Python pg8000, verified authenticated live Neon endpoint. Incorrect hosting commands/root and initial 401 were corrected by setting npm run build, project roots, separate tokens and fresh deployments. One original live DB test skipped; 25 local tests passed, Groq mocked tests and MCP transport passed. Developer configured cloud credentials, tested live UI and reviewed changes. The final demo uses local footage and AI narration, not a claimed live recording.

**Stack & links.** Next.js, TypeScript, Tailwind, FastAPI, MCP, Groq, Neon PostgreSQL/pg8000; Vercel and Render. Live: https://proof-mesh-eosin.vercel.app/ | Code: https://github.com/SRCarlo/ProofMesh. Synthetic data only.
