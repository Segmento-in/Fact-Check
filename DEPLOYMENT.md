# Deployment Configuration

## Access modes (`PUBLIC_MODE`)

The backend supports two runtime modes:

- **Local development (`PUBLIC_MODE=false`, default):** Saved-Claim and Evidence Check endpoints accept loopback requests only and return `403 local_only` for remote origins.
- **Public hosting (`PUBLIC_MODE=true`):** Hosted requests are allowed when the request `Origin` matches `CORS_ORIGINS` (`403 origin_not_allowed` otherwise). In-memory UTC daily quotas apply per global deployment and per visitor IP (`PUBLIC_DAILY_EXTRACTS` defaults to `30` global / `6` per visitor; `PUBLIC_DAILY_CHECKS` defaults to `10` global / `3` per visitor).

Never put backend secrets in frontend environment variables, spoof `Host` or forwarded IP headers, or weaken TLS or SSRF protections.

## Frontend (Vercel or standalone Next.js)

- **Root directory:** `frontend`
- **Install:** `npm ci`
- **Build:** `npm run build`
- **Start (standalone Node host):** `npm start`

| Variable | Example | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | `https://your-backend-host` | Backend origin without a trailing slash (defaults to `http://localhost:8000` locally). |

Set `NEXT_PUBLIC_API_BASE_URL` before building and redeploy after changing it, because Next.js embeds `NEXT_PUBLIC_*` values into browser JavaScript. Keep `GROQ_API_KEY`, `GROQ_EVIDENCE_API_KEY`, `TAVILY_API_KEY`, `APPWRITE_API_KEY`, `NEWSAPI_API_KEY`, and `NEWSDATA_API_KEY` on the backend only. The frontend claim-extraction request timeout is 280 seconds.

## Backend (`backend/`)

Configure these variables in your private `backend/.env` locally or in your backend host dashboard:

| Variable | Purpose / Default |
| --- | --- |
| `GROQ_API_KEY` | Required Groq API key for Claim extraction (and Evidence fallback if `GROQ_EVIDENCE_API_KEY` is unset). |
| `GROQ_EVIDENCE_API_KEY` | Optional separate Groq key for Evidence queries and verdict judgment. |
| `GROQ_CLAIM_MODEL` | Claim extraction model (default `llama-3.3-70b-versatile`). |
| `GROQ_JUDGE_MODEL` | Optional Judge model override; leave unset to reuse `GROQ_CLAIM_MODEL`. |
| `TAVILY_API_KEY` | Tavily Search API key for Evidence Check (leave blank to skip Tavily search). |
| `CLAIM_STORAGE_ENABLED` | Set `true` to enable Appwrite Claim storage (`false` by default). |
| `APPWRITE_ENDPOINT` | Appwrite Cloud HTTPS endpoint ending in `/v1`. |
| `APPWRITE_PROJECT_ID` | Appwrite project ID. |
| `APPWRITE_DATABASE_ID` | Appwrite database ID containing `fact_checker_content` and `fact_checker_claims`. |
| `APPWRITE_API_KEY` | Appwrite server API key (backend only). Free Appwrite projects pause when idle. |
| `EVIDENCE_SEARCH_ENABLED` | Set `true` to enable Evidence discovery (`false` by default). |
| `EVIDENCE_CAPTURE_ENABLED` | Set `true` to enable page capture fallback (`false` by default). |
| `EVIDENCE_JUDGE_ENABLED` | Set `true` to enable Evidence verdict judgment (`false` by default). |
| `CORS_ORIGINS` | JSON array of allowed origins without trailing slashes, e.g. `["http://localhost:3000"]` locally or `["https://fact-checker-one-taupe.vercel.app"]` in production. |
| `PUBLIC_MODE` | Set `true` on public servers for Origin checks and daily caps (`false` locally). |
| `PUBLIC_DAILY_CHECKS` | Global UTC daily Evidence Check cap when `PUBLIC_MODE=true` (default `10`). |
| `PUBLIC_DAILY_EXTRACTS` | Global UTC daily Claim extraction cap when `PUBLIC_MODE=true` (default `30`). |

Optional feed and timeout settings:

| Variable | Default |
| --- | --- |
| `ENABLED_FEEDS` | `["hackernews","medium","google_news","newsdata","newsapi"]` |
| `DEFAULT_FEED` | `all` |
| `NEWSAPI_API_KEY` / `NEWSDATA_API_KEY` | Empty by default; needed only for those feeds (Hacker News, Medium, and Google News RSS require no key). |
| `GOOGLE_NEWS_LANGUAGE` / `GOOGLE_NEWS_COUNTRY` / `GOOGLE_NEWS_EDITION` | `en-US` / `US` / `US:en` |
| `CLAIM_TIMEOUT_SECONDS` | `180` (max `180`) |
| `CLAIM_STORAGE_TIMEOUT_SECONDS` | `10` (max `30`) |
| `EVIDENCE_RETRIEVAL_TIMEOUT_SECONDS` | `60` (max `60`) |
| `EVIDENCE_JUDGE_TIMEOUT_SECONDS` | `30` (max `30`) |

## Backend hosting commands

- **Root directory:** `backend`
- **Python:** `3.12`
- **Install:** `pip install -r requirements.txt`
- **Start:**

```sh
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

- **Health endpoint:** `/health` (returns `{"status": "ok"}`).
- **Docker:** `backend/Dockerfile` builds from `python:3.12-slim` and exposes port `8000` (`uvicorn app.main:app --host 0.0.0.0 --port 8000`). Do not pass `--reload` in production.
