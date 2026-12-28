# AI assistance log

| Request | AI contribution | Verification / human review needed |
|---|---|---|
| Build ProofMesh per Dumroo problem 2 | Reused previous project’s signed identity, reputation, scheduling, recovery and audit engine; mapped features to 100-point rubric | Review official PDF, run sample |
| Use Groq, Neon, Next, TS, Tailwind, FastAPI, MCP, no Docker | Implemented PostgreSQL adapter/migration, HTTP Groq tool calls with fallback, real FastMCP role tools and remote Streamable HTTP server, typed responsive UI and server proxy | Live provider integration requires credentials; inspect permissions and model |
| Security testing | Reproduced identity spoofing, review fraud, bad submission, stop, replay, signature and permission checks; added mocked Groq and live local MCP transport tests | Run tests again with local and disposable Neon DB |
| Deploy Render/Vercel | Wrote blueprint, environment examples and Windows/GitHub deployment steps | User must deploy, verify provider quotas and hosted endpoints |
| Documentation | Architecture, threat model, one-page report, demo instructions, reproducible evidence | User should record final hosted demo and review disclosures |

AI wrote substantial portions of implementation and tests. Groq reasoning only emits short public tool rationale, not hidden chain of thought. No real personal data, no secret credentials, no paid API calls were used during construction. No claim of human manual testing or live cloud deployment.
