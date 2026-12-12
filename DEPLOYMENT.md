# Deployment configuration and current access boundary

## Readiness

The code builds, but the full hosted live workflow is NOT enabled by environment
variables alone. Saved-Claim and evidence endpoints require both a loopback client
IP and a localhost hostname. A request through a normal Render URL returns
`403 local_only`, even when all feature flags are true. This is the current
intentional access policy, not a missing key or CORS setting.

Before live hosting, scope authenticated access/Claim ownership and shared quotas,
then replace the local-only gate through a tested behavior Ticket. CORS is not
authentication. Do not spoof Host/client headers, disable TLS/SSRF safeguards or
remove the guard as a deployment workaround. No cloud environment change or deploy
is part of the repository publication. Hosted sample mode remains illustrative.

## Frontend (Vercel or another Next.js host)

Root directory: frontend. Install: `npm ci`. Build: `npm run build`.
For a standalone Node host, start with `npm start`.

| Variable | Value | Meaning |
| --- | --- | --- |
| NEXT_PUBLIC_DATA_SOURCE | sample or live | sample works as an illustrative hosted preview; live needs the access prerequisite above. |
| NEXT_PUBLIC_API_BASE_URL | https://YOUR-BACKEND.onrender.com | Backend origin, no trailing slash. Needed for live browser requests after access is implemented. |

Set public variables BEFORE building. Rebuild/redeploy frontend after changing
them: Next.js embeds NEXT_PUBLIC_ values into browser JavaScript. They are public.
Never put GROQ_API_KEY, APPWRITE_API_KEY, NEWSAPI_API_KEY or NEWSDATA_API_KEY in
frontend variables or next.config env. No frontend Appwrite secret/config is needed.
NODE_ENV is set by the framework/host; no custom browser Claim-timeout variable
exists. Current browser Claim ceiling is 280 seconds in the shipped source.

## Backend (current local configuration / future host reference)

Use actual values only in your private backend configuration or host dashboard.
The following enables the existing LOCAL pilot; it cannot bypass local_only on a
hosted URL. Keep hosted feature gates disabled until access is implemented.

| Variable | Local full-flow value / future reference |
| --- | --- |
| GROQ_API_KEY | Existing private Groq key; backend only. |
| GROQ_CLAIM_MODEL | Explicit selected model, for example openai/gpt-oss-120b used in the recent checks. Code default without an override remains llama-3.3-70b-versatile. |
| CLAIM_TIMEOUT_SECONDS | 180 |
| CLAIM_STORAGE_ENABLED | true for the local durable Claim flow; false by default. |
| APPWRITE_ENDPOINT | Existing supported Appwrite Cloud HTTPS endpoint ending /v1. |
| APPWRITE_PROJECT_ID | Existing Pulse/Appwrite project ID. |
| APPWRITE_DATABASE_ID | Existing database ID. |
| APPWRITE_API_KEY | Existing server key with required table/row/transaction access; backend only. |
| EVIDENCE_SEARCH_ENABLED | true locally; false by default. |
| EVIDENCE_CAPTURE_ENABLED | true locally; false by default. |
| EVIDENCE_JUDGE_ENABLED | true locally; false by default. |
| CORS_ORIGINS | JSON array: ["http://localhost:3000"] locally; future hosted example ["https://YOUR-FRONTEND.vercel.app"]. Use exact origins without a trailing slash. |

Reuse the existing private TablesDB tables fact_checker_content and
fact_checker_claims. Their IDs are code-owned constants, not additional env names.
No new table/schema/migration is needed for these published changes.

Optional variables:

| Variable | When needed |
| --- | --- |
| GROQ_QUERY_MODEL | Leave UNSET to reuse the Claim model; do not enter a placeholder model name. |
| GROQ_JUDGE_MODEL | Leave UNSET to reuse the Claim model. |
| NEWSAPI_API_KEY | Only for NewsAPI feed/discovery. |
| NEWSDATA_API_KEY | Only for NewsData feed/discovery; existing upstream limitations remain. |
| GOOGLE_NEWS_LANGUAGE / GOOGLE_NEWS_COUNTRY / GOOGLE_NEWS_EDITION | Existing locale options; defaults en-US / US / US:en. Google RSS has no API-key setting. |
| CLAIM_STORAGE_TIMEOUT_SECONDS | Default 10; existing maximum 30. |
| EVIDENCE_SEARCH_TIMEOUT_SECONDS | Default 15. |
| EVIDENCE_QUERY_TIMEOUT_SECONDS | Default 10. |
| EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS | Default/maximum 60. |
| EVIDENCE_JUDGE_TIMEOUT_SECONDS | Default/maximum 30. |

Current budgets remain: up to four Claim model calls; one retrieval plus up to
three sequential source comparisons per selected-Claim attempt; one Judge call
per comparison; no automatic retry/fallback. Provider quotas and semantic output
quality are not guaranteed by a longer timeout.

## Hosting commands (after the access prerequisite)

Render native Python service: root backend, Python 3.12, build
`pip install -r requirements.txt`, start:

```sh
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Health path: /health. Render supplies PORT; do not use --reload in a hosted process.
If using the existing Dockerfile instead, it binds port 8000; match PORT=8000 in
that service configuration. No Dockerfile change was required for this publication.

Backend restart/redeploy applies backend configuration. Frontend public-variable
changes need a new build. A successful merge/build/health response does not prove
saved Claim, discovery, classification or live semantic quality works online.
Check actual deployed commit and approved access behavior after a separately
scoped deployment; no deployed runtime is claimed verified by this guide.

## Authoritative references

- https://nextjs.org/docs/app/guides/environment-variables
- https://render.com/docs/deploy-fastapi
- https://render.com/docs/web-services

Active variable names/defaults and loopback behavior were checked against this
repository's config, Data Source, Claim and evidence routes. No actual env file,
secret value or cloud secret setting was read, copied or published.
