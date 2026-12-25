# MobileBreak

> **⚠️ HONEST FAIL ARCHIVE — Gemini final review: FINAL_VERDICT: FAIL (2026-12-25).**
> This project did not pass final review and is archived as-is for the record.
> Findings below are not endorsed as a validated result. See `review/FINAL_VERDICT_R1.md`.

Audit Obsidian community plugins that declare `isDesktopOnly: false` but
execute an unguarded Node.js/Electron `require()` while their shipped
`main.js` bundle initialises — behaviour official guidance forbids for
mobile-declared plugins.

Headline (25 Dec 2026, frame 12,145, sample 1,000): frame-weighted
**1.21%** of determinable mobile-declared plugins; **8.21%** in the
top-200-by-downloads census; 8.74% download-weighted; 5/681 sampled
plugins crash at load under a mobile-shaped loader. See
`RESULTS_SUMMARY.md` and `paper/paper.pdf`.

## CLI
Requires Node.js (sandbox) and Python 3.10+.

```bash
PYTHONPATH=src python3 -m mobile_break vinzent03/obsidian-git
PYTHONPATH=src python3 -m mobile_break ./local-plugin-dir --json
```
Exit 1 = strict load-break, 0 = determinable without load-break
(including unconditional-require), 2 = indeterminate/oversize/fetch error.

The sandbox executes third-party bundle code in a `node:vm` context with
no filesystem/network bindings and a 2s timeout, in a throwaway
subprocess. It is a loader model, not a security boundary — only run it
on plugins you would install.

## Reproduce
`scripts/collect.py` (sample collection), `scripts/analyze.py`
(regenerates `results/summary.json` from `data/main_records.jsonl`,
reusing `src/mobile_break/core.py`), `scripts/verify_all.py`, tests in
`tests/`.
