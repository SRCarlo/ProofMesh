# Dumroo Hackathon — ProofMesh submission checklist

Official brief deadline: 28 Dec 2026, 7:00 PM IST. Submit before the portal's displayed deadline/code freeze. The portal's exact fields may vary; the brief requires working code plus setup/attack instructions, short demo, and a one-page report with design, attack results, omissions and AI log.

## Submit these three items
1. Source code: https://github.com/SRCarlo/ProofMesh (ensure judges can access; verify README/setup instructions and all source files on final revision). Keep .env/.env.local, every API key, database password, backend token and demo access code out of the repository.
2. Short demo MP4: ProofMesh-Simple-English-Demo.mp4 (local demo with narrated deployment summary). Watch once to confirm sound and visuals. If judging requires a live recording, record the hosted version instead.
3. Single-page report: ProofMesh-One-Page-Report.pdf (design, measured attack outcomes, omissions, AI log).

Supporting files: setup/attack instructions, separate attack report, full AI log, project description, pre-deployment reproducible test evidence. Provide the live app URL https://proof-mesh-eosin.vercel.app/ and private demo access code via a judge-only field/channel. Do not grant backend token, Groq or Neon credentials.

## Before submission
- [ ] Open the live app and test sign-in from an incognito browser.
- [ ] Make sure the live Render health endpoint works; verify Groq actual tool-call status in the timeline (fallback is explicitly labeled).
- [ ] Resume network, complete sample task and all three attacks; export current evidence (audit tab).
- [ ] Verify GitHub source permissions; confirm latest pg8000 code and docs are pushed.
- [ ] Re-run the automated test suite on the final code and record test outcomes truthfully.
- [ ] Replace outdated README/docs in GitHub with current sections; add final one-page PDF and AI log.
- [ ] Confirm video shows all three attacks and collaboration, includes no secrets.
- [ ] Confirm one-page PDF is exactly one page.
- [ ] Fill in project name, Problem 2, description, GitHub URL, deployed URL, demo video link/file and report per portal.
- [ ] Click Submit; save confirmation or tracking receipt before cutoff.

## Final round readiness
The official brief says finalists may explain their code and make a small change in a 15-minute live call. Prepare to explain Network._discover, Network._authenticate, Network._review, Network._receipt, independent verification, stop behavior, Groq fallback, the pg8000 database adapter and the MCP endpoint. Practice changing one scoring penalty or a synthetic dataset constraint and rerunning a test. No need to overbuild.
