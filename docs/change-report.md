# Change report — README (DRAFT → REFIT, public edition v3.7 → v3.7.1 legibility pass)

## 1. What existed
New repository: no README at creation. Shipped content: `SKILL.md` (v3.7), `references/01–10`, `assets/template/` (engine + 18 tools + fonts + neutral starter demo + template fixture + empty optional guards), `examples/` (softlimb-150s, starter-demo), `assets/editorial/`, `site/`, `LICENSE`, `.gitignore`.

## 2. What was written (DRAFT, grounded only)
- `README.md` — banner (light/dark) · 5 real badges · H1 · one-liner + English sub · jump links · TL;DR blockquote · 12 H2 sections: what it is, one command, five-station pipeline, grammar (9 templates · 5 transitions), five gates (+ what each gate cannot catch), quickstart, skill files table, public films table (SoftLimb 150 s, Starter demo 21 s) + one real frame, long films (acts + style lock + chunks), repository map, limits, website, citation & contributing, license & third-party material.
- Every number comes from in-repo evidence: SoftLimb `pipeline_full_chunked.log` (179.9 s wall vs 350 s single pass, 9000 frames / 150.00 s, qa 0 FAIL 1 WARN 23 PASS), Starter demo `qa/qa.log` (53 s render, qa 0 FAIL 0 WARN 23 PASS, 21.000 s, −14.0 LUFS), doctor 16 PASS, acts round-trip + 10/10 sabotage battery, chunk MAE 0.000.

## 3. readme-refit checks
| Check | Result |
| --- | --- |
| `check_readme.py README.md --type skill` | **100.0 / 100 (A+)** · 29 pass · 0 warn · 0 fail (`docs/readme-score.json`) |
| `readme_inventory.py README.md --json docs/readme-baseline.json` | baseline frozen: 62 blocks · 17 links · 12 images · 145 inline-code tokens · 147 numbers |
| `readme_inventory.py README.md --compare docs/readme-baseline.json` | **PASS** — 0 missing, 0 changed (`docs/content-lock-report.md`) |
| `svg_check.py assets/editorial` | 6 files · 0 errors · 0 warnings (0 `<text>`, 0 `font-family`, no remote refs, pairs present, within size budgets) |
| Real-render QA | light & dark previews rendered in headless Chrome; banner label/ruler overlap fixed before freeze |

## 4. P0 / P1 / P2
- P0 (presentation): centered banner, badge row, jump-link TOC, TL;DR, section order (what → command → pipeline → grammar → gates → quickstart → examples → map → limits → citation).
- P1 (additions): three editorial SVG pairs (`assets/editorial/`), generator (`assets/editorial/src/make_art.py`), one real evidence frame (`examples/softlimb-150s/out/poster.jpg`), citation BibTeX, related-project links.
- P2 (text edits after freeze): none — the baseline was frozen after the final copy edit.

## 4b. v3.7.1 legibility pass (2026-12-20)
- Redrew all three editorial SVG pairs for GitHub's ~880 px column: canvas labels 11–13 px → 18–27 px, title 58 → 64 px, strokes 1.4–2.4 → 1.8–4.4 px, fewer tiny labels; light and dark palettes re-tuned (every text role ≥ 5.1 : 1 contrast in both modes, see `docs/illustration-brief.md`).
- Added an HTML `<sub>` caption under every figure (editorial vs real frame labelled explicitly) and rewrote README copy for plainer wording; same facts and numbers.
- Re-ran readme-refit: `check_readme` 100 / 100 (29 pass), baseline 62 blocks, `svg_check` 6 files 0 errors 0 warnings (hero 75.5 KB, spots 31.7 / 45.8 KB).

## 4c. v3.7.2 user-facing cleanup (2026-12-20)
- Removed every meta / process caption from the README ("editorial illustration, not a screenshot", "light/dark versions", "real frame, not an illustration") and from the site's films section — captions and copy now speak to users, not about how the page was produced.
- Alt text kept descriptive only (no "light version" suffix); the license section no longer explains how the illustrations are generated (that lives in `docs/illustration-brief.md`).
- Re-ran: `check_readme` 100 / 100 (29 pass), baseline 61 blocks, `copy_lint` 0 / 0, `repo_audit` 19 / 0 / 0, site 1280 light/dark + 390 px no overflow, no broken images.

## 5. Open items
- Chinese-primary copy with English sub-line (matches the maintainer's other skill repositories). No English full translation.
- Only public, redistributable material is linked from the README; unpublished research is intentionally absent.
