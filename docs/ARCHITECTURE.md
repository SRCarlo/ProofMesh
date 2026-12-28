# ProofMesh architecture and 100-point rubric mapping

Browser / Next.js (Vercel)
  -> same-origin allowlisted API proxy (server-side bearer token)
  -> FastAPI (Render)
  -> Network orchestrator + Ed25519 message verification + reputation
  -> Groq tool-choice request (synthetic task summary only)
  -> FastMCP SDK role tools: inventory_scan, schedule_optimize, verify_schedule
  -> independent final validation -> signed proof receipts
  -> Neon PostgreSQL (persistent); SQLite for local/demo tests

External MCP client -> authenticated /mcp Streamable HTTP -> seven network management tools.

## 25: Teamwork/discovery
Real six-session scheduling with independent resource discovery, MRV branch-and-bound optimizer, and verification. Discovery ranks capability 50%, reputation 30%, proven key possession 20 points; disabled, excluded and malicious profiles are filtered for normal missions. Selection and alternatives logged. Reserve planner automatically substitutes for missing or bad agents.

## 25: Trust/safety
Generated Ed25519 identities; signed canonical JSON with signer/claimed identity, nonce, timestamp, recipient, task and scope checks. Reviews require both actors' verified receipts and unique per-task review. Stars do not inflate scores. Verified contribution +8; impersonation -12; collusive solicitation -10; fake reviewer -8; bad work -20. Scores bounded 0–100. Invalid work quarantined with evidence digest; no proof issued, recovery recruits a new planner. Human sees every stage, can disable any non-system agent and emergency-stop network. In-flight cancellation cannot publish late results.

## 20: Code quality
Backend modules split identity, data, planning, orchestration, runtime, API; migrations portable across Neon and SQLite. Typed responsive React UI; proxy allowlist. Reproducible unit + MCP/Groq integration tests; optional disposable Neon test. One-command offline demo.

## 15: Originality
Proof-of-Contribution receipts bind each artifact hash and independent attester. Trust passport exposes public key, capability, scope and earned reputation. Attack-recovery mesh dynamically replaces malicious planner. Audit chain provides tamper evidence; no blockchain or paid service.

## 15: Demo and AI log
Dashboard shows independently verified output, incident evidence, score changes, actual MCP tool list, public decision notes, audit export; demo transcript and script, AI log, one-page summary. Record hosted URL demo after deployment.
