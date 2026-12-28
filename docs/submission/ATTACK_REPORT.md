# Attack report — ProofMesh

The following are measured results of the fresh, reproducible local demo (SQLite + deterministic tool fallback). The developer separately reported successfully testing all features on the hosted deployment. Live reputation scores can differ because PostgreSQL persists reputation and task history; the exact hosted scores are not asserted here.

| Attack | Attempt | Network response | Fresh local reputation result |
|---|---|---|---|
| Impersonation | Phantom signs a message as itself but claims Scout's identity; also attempts a forged Scout signature | Signer and claimed identity must match; invalid signature rejected; Scout not penalized | Phantom 50 to 38; Scout unchanged |
| Fake reviews | Phantom solicits three extra synthetic accounts to submit five-star reviews without verified participation | Reject reviews without task participation and verified contribution; prohibit duplicates; ratings cannot increase score; authenticated solicitation penalized | Phantom 38 to 28; each Echo account 50 to 42 |
| Bad work | Phantom submits duplicate/invalid assignment and a false completion claim | Guardian independently detects eight constraint violations in this run; invalid artifact quarantined, no malicious receipt; discovery recruits a replacement; corrected output independently verified | Phantom 28 to 8; replacement Architect succeeds |

## Measured outcome
- Normal collaboration: 6 sessions scheduled, 43 independent checks, 3 signed valid contribution receipts.
- Normal + recovery missions: 2 verified tasks, 6 signed receipts; all exported receipts valid.
- 6 blocked incident records across the three scenarios (one impersonation, four fake-review records, one bad-work record).
- Emergency stop: active task cancelled, no late task completion or contribution receipt, resume did not restart cancellation.
- Audit chain integrity: valid.
- Archived original backend tests: 25 passed; 1 optional live Neon test skipped. Mock Groq success and rate-limit fallback and real local MCP transport tests passed. The developer later connected live Neon and confirmed Groq configured via authenticated Render API and reported full live feature tests. Current pg8000 revision should be rerun before final freeze.

## Honest limitations
A central operator generates identity keys, not a decentralized PKI; operator/database compromise is outside the threat model. The hash chain detects local modification but has no independent external anchor. The demo uses a deterministic optimizer/validator and optional Groq tool choice, not autonomous arbitrary tool permissions. All tests use a synthetic sandbox; no real people, payments or public posting.
