# Refit brief — research-explainer-video README

- Mode: **DRAFT → REFIT** (the copy is authored from repository evidence, frozen as baseline, then dressed with readme-refit's editorial layer).
- Tooling: readme-refit v1.0 (`repo_scan.py`, `readme_inventory.py`, `check_readme.py --type skill`, `svg_check.py`).
- Audience: researchers / agent users who want a finished 2–3 minute research promo film from a paper (PDF **or** LaTeX) + repo/README + website.
- Content sources (all verifiable in-repo): `SKILL.md`, `references/01–10`, `assets/template/tools/*.py`, `examples/softlimb-150s/qa/*.log`, `examples/starter-demo/qa/qa.log`, `references/05-pipeline-and-qa.md` §6.
- Public-edition rule: only public third-party papers (SoftLimb, arXiv:2612.25893) and synthetic demo content appear in examples; no unpublished or under-review work of the author, no reverse-engineering write-up of any specific film.
- First-screen contract: banner (light/dark) → 5 real badges → H1 → bold one-liner + English sub → jump links; TL;DR + Quickstart by the 5th screen.
- Editorial layer (readme-refit "1 hero + 2 spots", hand-built SVG, outlined type, light/dark pairs):
  - `assets/editorial/banner{,-dark}.svg` — paper sheet → 17-shot dark/light film strip (tunnel / whip / curtain / flash marks) → film frame tile.
  - `assets/editorial/strip{,-dark}.svg` — five-station pipeline (audio · preflight · render · qa · deliver).
  - `assets/editorial/templates{,-dark}.svg` — nine shot templates + transition legend.
  - Generator: `assets/editorial/src/make_art.py` (fontTools outliner over `assets/template/fonts/Inter.ttf`, 0 `<text>` nodes).
- Real media kept as evidence (not redrawn): `examples/softlimb-150s/out/poster.jpg` (real frame 2.6 s), example mp4s, QA logs.
- P2 candidates (not applied, for maintainer): none required; optional English translation of section bodies.
