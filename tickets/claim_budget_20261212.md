# Fit Claim Extraction work within current Groq limits

**Blocked by:** None for offline implementation. User approved retaining the
model/allowance and slower bounded processing. Existing extraction/saved-read
public test seams and atomic storage are reused; no new remote issue.

**What to build:** an entire Article can pass through smaller bounded model
requests, provider-directed waiting and existing exact grounding, with one final
atomic save and honest errors. See the dated Claim Budget specification.

- [x] Red -> green full-article HTTP tracer and fixed global source locations.
- [x] At most four calls, 4,096 completion tokens/call, finite model/client deadlines.
- [x] Bounded header-directed waiting; no duplicate uncontrolled retries.
- [x] Size/truncation handling never drops source words or stores partial output.
- [x] Same configured model, existing review/provenance, exact replay unchanged.
- [x] Safe errors distinguish rate/request-size/invalid/provider failures.
- [x] Focused/full tests; separate reviews; glossary/debt/graph/architecture notes.
- [x] Guarded User delivery if Desktop remains read-only; no env edits/publication.
- [ ] User native installation/restart and bounded live verification (not performed by this patch).
