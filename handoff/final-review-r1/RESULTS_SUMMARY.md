# P096 MobileBreak — Results summary

Frame 12,145 Obsidian community plugins (25 Dec 2026); sample 1,000
(top-200 downloads census + 800 random rest, seed 9602). Eligible
(`isDesktopOnly: false`) 749; determinable 681 (resolved 664,
unconditional-require 12, strict load-break 5); indeterminate 64,
oversize 4, desktop-only 245, manifest fetch error 6.

- Headline unweighted: 17/681 = 2.50% (Wilson 95% CI 1.56–3.96%)
- **Headline frame-weighted: 1.21%** (strict-only 0.56%; ≈101 positives
  among ≈8,301 determinable in frame)
- Top-200 census: 11/134 = 8.21% (4.65–14.10%); rest: 6/547 = 1.10%
  (0.50–2.37%); download-weighted 8.74%
- Updated 2025+: 14/613 = 2.28%; after 2026-05-12: 9/539 = 1.67%;
  before: 8/142 = 5.63% (not causal)
- Positives: 17 distinct authors; first module path 6, electron 5,
  child_process/timers/promises/events/buffer/fs/http 1 each
- Manski bounds over eligible: [2.27%, 11.35%]
- Manual audit 40/40 agreed (all 17 positives + 23 random, seed 9603,
  single annotator)
- Pilot (seed 9601): GO gates passed; dual-oracle correction disclosed
  in SPEC_FREEZE.md

Non-claims: load-time only (lower bound on mobile breakage); sandbox is
a loader model, not a device; electron treated as unavailable per
official docs; novelty search targeted, not systematic.
Full numbers: `results/summary.json` (single source).
