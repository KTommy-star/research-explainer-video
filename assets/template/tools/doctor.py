#!/usr/bin/env python3
"""Environment self-check: `python tools/doctor.py` — tells you exactly what works and what to install.

Checks: Python version · Python packages · Chrome · ffmpeg (image2pipe + H.264 encoder) · poppler (pdftotext/pdfinfo/pdftoppm)
        · bundled font · optional OCR (rapidocr) · optional [--net] edge-tts connectivity.
Exit code 0 = required checks pass (warnings allowed), 1 = at least one required item missing.
"""
import argparse, importlib.util, os, platform, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent
SK = TPL.parent.parent


def has(mod):
    try:
        return importlib.util.find_spec(mod) is not None
    except Exception:
        return False


def find_chrome():
    cands = [os.environ.get("CHROME_PATH", "")]
    if platform.system() == "Darwin":
        cands += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  "/Applications/Chromium.app/Contents/MacOS/Chromium",
                  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    elif platform.system() == "Windows":
        cands += [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]
    else:
        cands += ["/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium"]
    for c in cands:
        if c and Path(c).exists(): return c
    return shutil.which("google-chrome") or shutil.which("chromium") or ""


def find_ffmpeg():
    cands = [os.environ.get("FFMPEG", "")]
    try:
        import imageio_ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands += [shutil.which("ffmpeg") or "", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg",
              os.path.expanduser("~/Library/Application Support/bilibili/ffmpeg/ffmpeg"),
              "/Applications/Downie 4.app/Contents/Resources/ffmpeg", "/Applications/Trae CN.app/Contents/Resources/app/bin/ffmpeg"]
    for c in cands:
        if not c or not Path(c).exists(): continue
        try:
            enc = subprocess.run([c, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=10).stdout
            fmts = subprocess.run([c, "-hide_banner", "-formats"], capture_output=True, text=True, timeout=10).stdout
        except Exception:
            continue
        if "image2pipe" not in fmts: continue
        if "libx264" in enc: return c, "libx264 (H.264 High)"
        if "libopenh264" in enc: return c, "libopenh264 (Baseline draft)"
        if "h264_videotoolbox" in enc: return c, "h264_videotoolbox"
    return "", ""


def find_poppler():
    names = ["pdftotext", "pdfinfo", "pdftoppm"]
    out = {}
    for n in names:
        p = shutil.which(n) or (f"/opt/homebrew/bin/{n}" if Path(f"/opt/homebrew/bin/{n}").exists() else "")
        out[n] = p
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--net", action="store_true", help="also test edge-tts connectivity")
    args = ap.parse_args()
    rows = []; fails = 0; warns = 0

    def add(name, ok, msg, required=True):
        nonlocal fails, warns
        if ok: rows.append(("PASS", name, msg))
        else:
            rows.append(("WARN" if not required else "FAIL", name, msg))
            if required: fails += 1
            else: warns += 1

    add("python", sys.version_info >= (3, 10), f"{platform.python_version()} ({platform.system()} {platform.machine()})")
    pkgs = [("playwright", True, "pip install playwright"), ("PIL", True, "pip install pillow"), ("numpy", True, "pip install numpy"),
            ("imageio_ffmpeg", True, "pip install imageio-ffmpeg  (gives libx264 H.264 High)"), ("jsonschema", True, "pip install jsonschema"),
            ("edge_tts", False, "pip install edge-tts  (neural TTS narration)"), ("cv2", False, "pip install opencv-python-headless  (motion/QR/pixel scan)"),
            ("qrcode", False, "pip install 'qrcode[pil]'  (QR codes for outro)"), ("rapidocr_onnxruntime", False, "pip install rapidocr_onnxruntime  (OCR for scanned PDFs)")]
    for mod, req, hint in pkgs:
        add(f"pkg:{mod}", has(mod), "installed" if has(mod) else "missing — " + hint, required=req)
    chrome = find_chrome()
    add("chrome", bool(chrome), chrome or "Google Chrome not found (install Chrome, or `playwright install chromium` + adapt render.py)", required=True)
    ff, enc = find_ffmpeg()
    add("ffmpeg", bool(ff), (ff + " · " + enc) if ff else "no ffmpeg with image2pipe + H.264 — pip install imageio-ffmpeg", required=True)
    if ff and "libx264" not in enc:
        rows.append(("WARN", "ffmpeg-quality", f"current encoder: {enc} — pip install imageio-ffmpeg or brew install ffmpeg for H.264 High"))
        warns += 1
    pop = find_poppler()
    missing_pop = [k for k, v in pop.items() if not v]
    add("poppler", not missing_pop, "pdftotext/pdfinfo/pdftoppm found" if not missing_pop else "missing " + ",".join(missing_pop) + " — brew install poppler / apt install poppler-utils (PDF digest & page render need it)", required=not missing_pop)
    add("font:Inter", (TPL / "fonts" / "Inter.ttf").exists(), "bundled fonts/Inter.ttf" if (TPL / "fonts" / "Inter.ttf").exists() else "fonts/Inter.ttf missing (falls back to system sans)", required=True)
    add("schema", (SK / "assets" / "storyboard.schema.json").exists(), "assets/storyboard.schema.json", required=True)
    tool_names = ["_workspace", "snap", "qa_layout", "render", "tts_edge", "fit_narration", "make_audio", "qa_art", "qa", "qa_script", "qa_semantics",
                  "style_extract", "paper_digest", "init_project", "review_packet", "pipeline", "acts", "doctor"]
    missing_tools = [n + ".py" for n in tool_names if not (HERE / (n + ".py")).exists()]
    add("tools", not missing_tools, f"{len(tool_names)}/{len(tool_names)} pipeline scripts present" if not missing_tools else "missing " + ", ".join(missing_tools), required=True)
    if args.net and has("edge_tts"):
        try:
            import asyncio, edge_tts
            async def _probe():
                return [v for v in await asyncio.wait_for(edge_tts.list_voices(), timeout=12)]
            voices = asyncio.run(_probe())
            add("net:edge-tts", len(voices) > 100, f"{len(voices)} voices reachable", required=False)
        except Exception as e:
            add("net:edge-tts", False, f"offline or blocked: {str(e)[:80]} (draft fallback: python tools/make_audio.py --resay)", required=False)

    w = max(len(r[1]) for r in rows)
    for st, nm, msg in rows: print(f"{st}  {nm:<{w}}  {msg}")
    print(f"\n==== DOCTOR: {fails} FAIL · {warns} WARN · {len(rows) - fails - warns} PASS ====")
    if fails: print("Fix FAIL items above, then re-run `python tools/doctor.py`.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
