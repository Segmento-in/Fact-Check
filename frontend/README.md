# Fact Checker Frontend

Install `npm ci`; run `npm run dev`; verify `npm test`, `npm run lint`, `npm run build`.
The root [deployment guide](../DEPLOYMENT.md) lists all deployment settings.

`NEXT_PUBLIC_DATA_SOURCE=sample` shows illustrative reports. `live` enables Article
URL -> saved Claims -> one selected Claim checked automatically against up to three
source articles. Public API URL must be configured before building a hosted bundle.
No backend provider/Appwrite key belongs in frontend environment variables.

Real per-quote labels are separate from final Claim Verdict/Confidence/report.
Review-required Claims permit acknowledged discovery only. Empty/failed searches
never manufacture a truth label. Saved Claims/evidence APIs are currently local-only;
a hosted frontend cannot complete the live flow until authenticated access is built.
