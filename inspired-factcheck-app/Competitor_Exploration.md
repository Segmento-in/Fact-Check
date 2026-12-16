# Competitor exploration

Goal: run each project where practical, understand its code and user experience, and identify ideas and trade-offs for Fact Checker.

```mermaid
flowchart LR
    A[Pick a project] --> B[Read its code]
    B --> C[Set it up and run a small test]
    C --> D[Draw how it works]
    D --> E[Compare with Fact Checker]
    E --> F[Save useful ideas and trade-offs]
```

Budget: zero spending. Check free limits before using any service. Use diagrams and simple English in the notes.

For each repository, adapt the model provider to Groq where practical. Record all changes and any differences from the original project. Put each project's presentation and notes inside that project's folder.

Each project gets its own evolving notes. Distinguish what code shows, what a live run confirms, and what remains uncertain. Record changes made to get a project running and avoid recording API keys.

| Project | Status | Notes |
| --- | --- | --- |
| FactAgent | Adapted test run | [FactAgent](FactAgent/exploration/FactAgent_Notes.md) |
| fact-verification-pipeline | Not started | |
| factcheck | Groq test run | [Run guide](factcheck/RUNNING_GUIDE.md) |
| factool | Groq online test run | [Factool notes](factool/exploration/Factool_Notes.md) |
| fake-news-and-misinformation-detection | Original classifier restored and tested | [Run guide](fake-news-and-misinformation-detection/RUNNING_GUIDE.md) |
| Automated-Fact-Checking-Resources | Research library; Claim extraction reviewed | [Notes](Automated-Fact-Checking-Resources/exploration/Claim_Extraction_Notes.md) |
| FakeNewsDetector-System-NLP | Not started | |
| fact-checking-nlp | Research pipeline; setup issues found | |

TruthLens was previously run by the user; its findings have not yet been recorded here.

## Cross-project findings

No comparisons confirmed yet. Add findings as each project is reviewed and tested.





