# Threat model

Trust boundaries: human operator controls local API; provisioned synthetic agent private keys sign agent messages; registry binds ID to public key, synthetic owner and permissions; SQLite records state. No tools can interact with the external world. A local operator and code/runtime/database are trusted.

| Attack | Exact demonstration | Control | Residual risk |
|---|---|---|---|
| Impersonation | Phantom uses own signature with Scout claim; second forged-as-Scout envelope | Public-key verification, equality of signer/claim, fresh timestamp, unique nonce; attributable penalty only | Compromised keys or registry/host compromise |
| Fake reviews | Three distinct test identities endorse Phantom without verified participation, following signed solicitation | Verified task and contributor receipts, no self/same owner, unique task/reviewer/subject, no stars-to-score effect | Colluding valid workers, repeat valid trivial tasks, owner claims not KYC |
| Bad work | Phantom repeats assignment, changes room, claims wrong objective | Independent constraint validation, no receipt, attributable penalty, fresh planner discovery | Malicious source data or colluding/compromised verifier / supervisor |
| Replay | Send same authenticated nonce | DB unique nonce, timestamp freshness | Bounded trust in local clocks |
| Human stop | Stop during worker pause/search | Lock, cancelled status, cooperative cancellation and late-result rejection | Not a sandbox for arbitrary third party code; no external side effects in this app |

Hash-linked events detect ordinary post-write tampering but attackers with full database access can rewrite the entire chain. Agent keys are intentionally generated at runtime and stored locally; not included in source. Single operator token optional for loopback, required if choosing remote exposure with TLS and proxy restrictions. No production-grade adversarial isolation, peer-to-peer transport, encryption-at-rest, load limits or distributed consensus. Browser UI exposes only public keys, never private keys. The project has not undergone independent security audit.

## Hosted boundary
The Next server-side proxy allows only predefined endpoints. Render operator bearer token is checked on REST and MCP. Optional Vercel demo access code gates the dashboard; leave it unset only for an intentionally public synthetic demonstration. Groq output can select only a role-scoped tool; server supplies arguments and independently verifies output. The central database contains agent private keys and must be treated as sensitive. Neon TLS and provider credentials protect the connection; a compromised database/operator could forge history. Hash chains detect local tampering but are not an externally anchored ledger.
