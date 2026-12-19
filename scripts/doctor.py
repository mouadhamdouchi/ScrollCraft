"""Run offline capability checks on the private runtime before enabling any skill."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    runtime = Path(sys.argv[1]).resolve(strict=True)
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(runtime / "browsers")
    os.environ["PATH"] = str(runtime / "bin") + os.pathsep + os.environ["PATH"]
    import numpy as np
    import skia
    from kokoro_onnx import Kokoro
    from playwright.sync_api import sync_playwright

    check(sys.version_info[:2] == (3, 13), "Expected Python 3.13")
    check(skia.Surface(16, 16) is not None, "Skia rendering unavailable")
    for name in ["ffmpeg", "ffprobe"]:
        binary = runtime / "bin" / (name + ".exe")
        version = subprocess.check_output([binary, "-version"], text=True)
        print(version.splitlines()[0])
    encoders = subprocess.check_output(
        [runtime / "bin/ffmpeg.exe", "-hide_banner", "-encoders"], text=True
    )
    check("libx264" in encoders and " aac " in encoders, "Missing x264 or AAC")
    subprocess.run(
        [
            runtime / "node/node.exe",
            "-e",
            "const r=require('remotion'); if(r.interpolate(1,[0,2],[0,10])!==5)process.exit(1);console.log('Remotion',r.VERSION)",
        ],
        cwd=runtime,
        check=True,
    )
    with sync_playwright() as pw:
        for engine in [pw.chromium, pw.webkit]:
            browser = engine.launch(headless=True)
            try:
                page = browser.new_page()
                page.set_content("<button onclick='this.textContent=42'>Run</button>")
                page.locator("button").click()
                check(page.inner_text("button") == "42", "Browser self-test failed")
                print(engine.name, browser.version)
            finally:
                browser.close()
    for asset in json.loads((runtime / "assets.json").read_text(encoding="utf-8-sig")):
        if asset["file"].endswith((".bin", ".onnx")):
            with (runtime / "voice" / asset["file"]).open("rb") as stream:
                check(
                    hashlib.file_digest(stream, "sha256").hexdigest()
                    == asset["sha256"],
                    "Invalid voice data",
                )
    voice = Kokoro(
        str(runtime / "voice/kokoro-v1.0.int8.onnx"),
        str(runtime / "voice/voices-v1.0.bin"),
    )
    samples, rate = voice.create("Follow the light.", voice="af_heart")
    check(
        rate == 24000 and len(samples) > 4800 and np.max(abs(samples)) > 0.02,
        "Kokoro produced invalid audio",
    )
    print("Kokoro English audio passed at 24 kHz")


if __name__ == "__main__":
    main()
