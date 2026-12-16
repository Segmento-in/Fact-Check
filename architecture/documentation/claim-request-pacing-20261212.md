# Stage 2 request pacing correction

Current Groq logs show 200 replies at 12:34:08, 12:34:18 and 12:35:22 IST on
12 Dec, then 429 at 12:35:27: 8000 TPM, 3403 used, 5345 requested. The old
4096-only check could send a request while 4597 remaining was insufficient.
A 4096-token reply alone does not prove its finish_reason; the synthetic HTTP
regression explicitly supplies length to exercise the four-call failure path.

Include prompt/schema/context/repair data plus reply allowance in conservative
byte-based pacing. Respect provider reset hints; keep four calls/16384 reserved
generation tokens. User approved AI/browser waits of 180/280 seconds. Real
provider validation, exact Claim Fence, review/provenance and atomic final save
are unchanged. No Source/classification/dashboard/diagram/history changes.
These are local mocked-contract checks; native installation/restart and actual
live completion remain separate. No live API call or remote publication here.
