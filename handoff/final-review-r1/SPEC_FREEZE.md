# P096 MobileBreak — SPEC FREEZE (2026-12-25, before main sample)

## Question
Among Obsidian community plugins whose latest release manifest declares
`isDesktopOnly: false`, how many nevertheless execute an unconditional
Node.js/Electron `require()` while their shipped `main.js` bundle is
initialising — and in how many does that break module loading outright
under a mobile-shaped loader?

## Frame
`obsidianmd/obsidian-releases` `community-plugins.json` frozen 2026-12-25
(12,148 entries; 3 removed-list ids excluded → frame 12,145), joined with
`community-plugin-stats.json` (downloads, updated). Latest GitHub release
assets `manifest.json` + `main.js` per plugin (12 MB cap).

## Pilot (seed 9601, top-100 sample 50 + rest 250)
Dual-oracle sandbox (below). After two stub-completeness fixes
(CodeMirror/Lezer externals; `document.createEvent`, stream globals —
each verified by live re-check of affected cases): resolved 195,
unconditional_require 6, strict_positive 4, sandbox_indeterminate 22,
desktop_only 72, manifest_fetch_error 1. Eligible (isDesktopOnly=false)
227 ≥ 150; indeterminate 22/227 = 9.7% ≤ 15%; headline positives 10 ≥ 8
across ≥6 authors with ≥3 updated 2025–2026. **GO.**

Pilot deviation disclosed: Gemini ideation specified a throwing require
oracle. Independent checking found mobile `require` of a Node builtin
hands back `undefined` (Obsidian Dev Toolkit mobile-load-check, read
2026-12-25), so the design was corrected to a dual oracle before freezing:
headline counts unconditional top-level require (throw model), with the
undefined model splitting load-break vs loads-but-crippled. This is a
definition correction toward the real loader, recorded here, not a
post-hoc gate relaxation: the ≥8-positive gate is applied to the headline
class as frozen below.

## Definitions (frozen)
- Eligible: latest-release manifest fetched and `isDesktopOnly === false`.
- Determinable: eligible, main.js ≤12 MB fetched, sandbox verdict in
  {resolved, unconditional_require, strict_positive}.
- Headline positive: determinable and bundle initialisation executes
  `require()` of a Node builtin or `electron` unguarded (throw oracle
  raises MobileUnavailable; guarded/try-caught requires do not count).
  Split: strict_positive = undefined oracle also crashes during
  initialisation after attempting such a require (load break);
  unconditional_require = undefined oracle loads (feature crippled).
- Headline: frame-weighted headline-positive rate among determinable,
  with unweighted, stratum, download-weighted, recent (updated ≥2025),
  pre/post 2026-05-12, leave-top-author-out and Manski
  (indeterminate+oversize+fetch-error) sensitivities.
- Non-claims: no claim about post-load feature crashes, security, or
  plugins outside the community directory; sandbox is a model of the
  mobile loader, not a physical device.

## Main sample (frozen)
Seed 9602: census of top-200 by downloads + random 800 from remaining
11,945. Ratio estimator with stratum weights (1 and 11945/800).
Manual audit: all headline positives + random resolved/indeterminate
to ≥40 cases, per-case notes, single annotator.
