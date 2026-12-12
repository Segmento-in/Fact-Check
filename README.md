# Fact Checker

Article URL -> grounded saved Claims -> choose one Claim -> bounded automatic
source search and up to three sequential source comparisons. The live view shows
validated per-quote relationship labels and real source links. It does not create
a final Claim Verdict, Confidence, Verification Report or review history.

## Run locally

Backend: Python 3.12, install `backend/requirements-dev.txt`, then from backend run
`python -m uvicorn app.main:app --port 8000`. Frontend: from frontend run `npm ci`
and `npm run dev`. Set environment variables as described in [DEPLOYMENT.md](DEPLOYMENT.md).
Actual env files and provider keys stay private; committed examples contain no keys.

## Verification

From backend: `python -m pytest -q`. From frontend: `npm test`, `npm run lint`,
`npm run build`. Browser fixtures: `npx playwright test -c playwright.evidence.config.ts`.
Ordinary checks mock external services and do not consume live model/provider quota.

## Shared project documentation

- [Backend language](backend/UBIQUITOUS_LANGUAGE.md) and [frontend language](frontend/UBIQUITOUS_LANGUAGE.md).
- [Claim extraction](backend/CLAIM_EXTRACTION.md), [storage](backend/CLAIM_STORAGE.md),
  [evidence retrieval](backend/EVIDENCE_RETRIEVAL.md), [classification](backend/EVIDENCE_CLASSIFICATION.md).
- [Frontend/backend contract](frontend/BACKEND_CONTRACT_NOTES.md).
- [Backend debt](backend/PONYTAIL_DEBT.md) and [frontend debt](frontend/PONYTAIL_DEBT.md).
- Reviewed structural graph artifacts remain in each component's graphify-out folder.

Historical implementation notes, tickets, local test output and installer backups
are maintained privately outside Git. Active contracts/glossaries/debt remain shared.

## Deployment status

Buildable local pilot. Saved Claims and evidence routes currently enforce a
loopback client and localhost hostname. Setting environment flags does not remove
this restriction: a hosted live flow returns `403 local_only`. See DEPLOYMENT.md
for exact configuration and the remaining authenticated-access prerequisite.
No Host spoofing or security-gate bypass is an approved deployment path.
