#!/usr/bin/env python3
"""Per-run workspace builder: every tool serves the engine from an isolated temp root.

Layout of the temp root:
  index.html, engine.css, engine.js, fonts/  -> symlinks to the template
  assets/, audio/                            -> symlinked to the storyboard's project dir (fallback: template)
  storyboard.json                            -> copy of the storyboard under test

This makes external project directories work (assets live next to storyboard.json), keeps the skill dir
read-only, and makes parallel renders (e.g. 3 segments) safe because every run has its own root.
"""
import os, shutil, tempfile
from pathlib import Path

ENGINE_FILES = ["index.html", "engine.css", "engine.js"]


def make_run_root(storyboard_path, template_dir):
    sb = Path(storyboard_path).resolve()
    tpl = Path(template_dir).resolve()
    root = Path(tempfile.mkdtemp(prefix="rev_run_"))
    for f in ENGINE_FILES:
        os.symlink(tpl / f, root / f)
    os.symlink(tpl / "fonts", root / "fonts")
    base = sb.parent
    for sub in ("assets", "audio"):
        src = base / sub if (base / sub).exists() else (tpl / sub if (tpl / sub).exists() else None)
        if src is not None:
            os.symlink(src.resolve(), root / sub)
    shutil.copyfile(sb, root / "storyboard.json")
    return root


def cleanup(root):
    shutil.rmtree(root, ignore_errors=True)
