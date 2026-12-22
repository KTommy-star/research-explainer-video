# Style brief — Phase-Change Soft Limb (third-party paper, arXiv:2612.25893)

## 1. One-line pitch (from the paper's abstract)
> "A pouch filled with HFE-71DE was integrated into a lightweight exoskeletal limb that produces rotational bending at a hinge… thick pouch actuator generated a larger volumetric expansion of 8.5 mm, compared with 5.8 mm for the flat design, while the flat actuator exhibited slightly higher actuation efficiency of 1.91 °/kJ compared with 1.88 °/kJ."

## 2. Dual-mode metaphor
- **Dark mode** = the mechanism world: hot pouch, vapour pressure, buoyant lift, hinge torque.
- **Light mode** = the evidence: real PDF pages, Fig. 4 / Tables I–III, the 8.5 vs 5.8 mm and 90° vs 33° comparisons.

## 3. Palette anchors (provenance: figures only — this paper has no website)
- `tools/style_extract.py --images img-000.png img-008.png img-012.png img-020.png` → clusters include `#0E0A16` (FLIR thermal background), `#2C1D45` (violet glow), `#966CE0` (violet), `#E0BB6C / #E06C70` (amber/coral thermal highlights); contrast report: ink/bg 18.4:1, accents 5.1–10.7:1.
- Final tokens: dark bg0 `#0e0a16`, deep `#150e24`, mid `#1f1636`, glow `#2c1d45`, ink `#fdf6ec`; accent1 `#9b7bf0` (cool violet = buoyancy/water), accent2 `#ffb054` (lamp amber = heat), accent3 `#e06c70` (thermal coral = hot/limb).
- Light paper: bg `#f7f4ef`, washes `#ece7f8 / #fff0dd / #f3e8ef`, ink `#171326`, accents `#4f38a0 / #a85a0e / #b03a3a`, navy `#180f2b`.
- **No reference palette tokens** — colours come only from this paper's figures; palette quarantine passes (identity blocklist ships empty, `qa_semantics.py`).

## 4. Type pairing
Editorial tech — Inter 800 display, Charter italic serif accents, SF Mono / mono eyebrows. Long official title handled with `titlePx` overrides (paper 76 px, outro 70 px) → 3 lines, no wrap.

## 5. Motif cast (meta.cast)
| id | role | source | grounding (verbatim from paper) | asset |
|---|---|---|---|---|
| g1 | hero: single-limb robot with pouch actuator at hinge, under a warm lamp | generated (ImageGen P4, qa_art PASS: 2688×1536, safe-zone luma 0.30, domΔE 3) | "Prototype of the single-limb robot with a phase-change soft actuator embedded in a 3D-printed exoskeletal limb" | `assets/hero_softlimb.png` |
| m1 | layered-pouch motif (thick spacer vs flat) | builtin `motif:stack` | "The thick actuator includes an internal spacer with a thickness of 2 mm…" | — |
| m2 | thermal-to-torque chain motif | builtin `motif:flow` | "The net torque acting on the limb can therefore be expressed as" | — |
| p1–p2 | real title page & p.4 (Fig. 4, Table I) | paper_page | paper.pdf p.1, p.4 | `assets/paper_page{1,4}.png` |
| p3–p5 | real Fig. 1 prototype, Fig. 3b pouch designs, Fig. 6a normal-water data | paper_figure | Fig. 1 / Fig. 3b / Fig. 6a | `assets/figs/*` (+ manifest.json) |

P4 prompt used `[LOCK] + [SUBJECT] + [SAFE ZONE] + [NEGATIVE]` (no HUD rings/UI/text, left 45% empty dark); one asset only, because the mechanism is abstract enough for builtin motifs + real figures.

## 6. Brand & chapters
- brand `S-LIMB` · brandSub `AMBIENT THERMAL ACTUATION`; chapters from the paper's own structure: `01 / MECHANISM`, `02 / THE PAPER`, `03 / HOW IT WORKS`, `04 / DESIGN QUESTION`, `05 / GEOMETRY`, `06 / WATER TEST`, `07 / ENERGY`, `08 / WHY IT FAILS`, `09 / HEATING METHODS`, `10 / SCOPE`, `11 / TAKEAWAY`, `ARXIV:2612.25893`.

## 7. Forbidden leftovers
No reference-project leftovers: none of the optional guards triggered — seed manifest and identity blocklist ship empty (`qa_semantics.py`: 0 hits; all visuals are this paper's own figures/pages or builtin motifs).

## 8. Post-audit corrections (2026-12-20)
- Deltas: geometry `+2.7 mm (reported) · −0.035 °/kJ (Table II 1.875 vs 1.91)`; water `+57° · −11.1 kJ` (≈60 kJ caveat kept in ledger); heating `−46 s · +2.7 °C`.
- Disclosures added on screen: kettle pre-heating 48 s / 14.4 kJ (S09 sub, S10 caption, S12 meta, S14 caption), thick-vs-flat spacer+fill confound (S07 caption, S13 item), single-pouch test provenance for 47.8/39.6 °C (S11 caption).
- `meta.theme.dark.accent3` set to the extracted FLIR coral `#e06c70` (palette check 0 WARN); `titlePx` 76 / 70 used for the long official title and outro.
