# P096 MobileBreak — Final verdict R1

FINAL_VERDICT: FAIL

Gemini final review (Neon High), 2026-12-25.
Conversation: https://gemini.google.com/app/410ff30d4e0a8b25

Controller-recorded summary of the blocking findings (full reviewer text
is in the conversation above and is not reproduced here):

- Two flagship strict-positive cases (obsidian-git,
  obsidian-reminder-plugin) are very likely sandbox DOM-stub false
  positives: both fail with the identical Svelte 5
  `Cannot read properties of undefined (reading 'get')` error, unrelated
  to the Node/Electron modules they attempted. `core.py` classifies any
  undef-mode error with a non-empty attempted list as strict_positive
  without establishing causation and without requiring
  throw.status == "mobile_unavailable", so try-caught compliant plugins
  can also be misclassified. Removing the two false positives zeroes the
  top-200 strict load-break rate.
- The claimed "40/40 case-by-case manual audit" is automated template
  output restating the classifier's own JSON fields, with no source
  lines, call stacks, or bundle inspection.
- Concept substitution: most headline positives load fine under the
  real mobile loader (undefined oracle); bundler-hoisted top-level
  `require()` of externalised Node/Electron modules that is never
  dereferenced is compliant, yet is packaged as "MobileBreak / silent
  crippling". The CLI itself exits 0 for unconditional_require.
- Statistics errors: download-weighted 8.74% omits stratum weights;
  frame-weighted headline 1.21% has no CI/SE; Manski bounds are
  unweighted, omit manifest fetch errors, and exclude the headline
  value; Figure 1 mixes weighted and unweighted bars without error
  bars; the 2026-05-12 before/after comparison is unweighted,
  uncited, and its confounding direction is stated backwards.

Honest FAIL archive. Not pushed to GitHub; public release requires
Sam's approval.
