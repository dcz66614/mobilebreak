# Novelty review (targeted search, 2026-12-25; absence not proven)

## Near neighbours found and distinguished
1. Obsidian developer docs, Mobile development
   (https://docs.obsidian.md/plugins/mobile, read 2026-12-25): Node/Electron
   APIs unavailable on mobile; `isDesktopOnly: true` prevents mobile install.
   Normative guidance, no population measurement.
2. Obsidian October self-critique checklist
   (https://docs.obsidian.md/oo/plugin, read 2026-12-25): "Don't use Node.js
   modules such as fs, path, or electron at the top level" when
   isDesktopOnly is false; gate behind Platform and require dynamically.
   This is the exact rule our headline operationalises; checklist, no audit.
3. eslint-plugin-obsidianmd `no-nodejs-modules` rule (npm.io listing read
   2026-12-25): source-level lint disallowing Node builtin imports unless
   guarded by Platform.isDesktop. Acts on developer source, not on the
   shipped bundle population; transitive bundled requires are out of scope.
4. Obsidian Dev Toolkit `obsidian-plugin-mobile-load-check`
   (https://mnaoumov.dev/obsidian-dev-toolkit/api/bundlers/obsidian-plugin-mobile-load-check/,
   read 2026-12-25): single-plugin build-time check evaluating main.js in a
   mobile-shaped node:vm context; require returns undefined for Node
   builtins. Closest mechanism neighbour — we adopt its loader semantics
   (dual oracle) but apply it as a population measurement over the community
   directory with sampling weights, which it does not report.
5. "I scanned 60 Obsidian community plugins locally" (dev.to, read
   2026-12-25): static scan of 60 plugins; 7 import child_process while
   declaring isDesktopOnly:false. Static import presence (including guarded
   or call-time imports), convenience sample, security framing; no load
   execution, no denominator discipline, no weights.

## Claim
No same-metric population measurement found in targeted search: shipped
bundle initialisation executed in a mobile-shaped loader, headline =
unguarded top-level Node/Electron require among determinable
isDesktopOnly:false plugins, split into load-break vs loads-crippled,
frame-weighted over the 12,145-plugin directory. Search was targeted,
not systematic; absence is not proven.
