# ProofMesh — Dumroo Problem 2
**Design:** Evidence-backed AI agent network. Scout finds resource candidates; Architect optimizes a real synthetic campus schedule; Guardian verifies independently. Discovery selects by capability, reputation, key possession and availability. Next.js/TypeScript/Tailwind, FastAPI, Groq API, MCP SDK, Neon PostgreSQL (SQLite offline).

**Trust and originality:** Ed25519 signed messages and independently attested artifact receipts; reputation is evidence-derived, not review-derived. Hash-linked audit events; trust passports; dynamic recovery. Human controls agent enable/disable, emergency stop and resume.

**Reproduced attacks:** (fresh baseline scores 50)
- Impersonation: Phantom signs while claiming Scout, rejected, Phantom 50→38, Scout unchanged.
- Fake reviews: three signed endorsers have no verified contribution; all rejected, each 50→42, soliciting Phantom 38→28.
- Bad work: invalid schedule rejected and quarantined; Phantom 28→8; alternate planner found, valid result published. No Phantom receipt.

**Results:** Six sessions scheduled, 43 independent checks, three contribution receipts per verified mission. 25 tests pass; one optional live Neon integration is skipped without a database URL. Real MCP Streamable HTTP transport and mock Groq success/429 tests pass. See evidence export. No live Groq/Neon or hosted deployment claims.

**Limitations:** Central operator controls identities, no decentralized registration or external audit anchoring. Single worker process, synthetic data only, no outbound real-world actions. Groq assists role selection/justification, deterministic engine solves/verifies. Stop prevents late commits; already-started HTTP call can finish within timeout. Free-tier cold starts and quotas apply. Deployment requires user's accounts and secrets.

**AI use:** AI helped scaffold, implement, test, and document code. See AI_LOG.md and demo script. Human should review code, configure secrets, verify hosted demo, and disclose AI use.
