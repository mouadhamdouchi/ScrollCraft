import base64
import hashlib
import html
import json
import re
import subprocess as sp

from base import get, put
from PIL import Image
from score import timestamp


def must(ok, why):
    if not ok:
        raise RuntimeError(why)


def storyboard(out, d, take):
    plan = get(out / "plan.json")
    esc = html.escape
    brand = esc(d["brand"])
    accent = d["accent"]
    if not re.fullmatch("#[0-9a-fA-F]{6}", accent):
        accent = "#ffbc7e"
    articles = []
    transcript = []
    for i, (s, p, e) in enumerate(zip(d["shots"], plan["shots"], take["events"])):
        a = timestamp(s["start"] / 60)[3:8]
        b = timestamp(s["end"] / 60)[3:8]
        at = timestamp(s["hit"] / 60)[3:11]
        x, y, z = s.get("frame", [0.5, 0.5, 1.1])
        act = (
            "Click " + s["click"]
            if s.get("click")
            else "Hover over " + s["hover"]
            if s.get("hover")
            else "Scroll"
            if "scroll" in s
            else "Hold"
        )
        action = esc(act) + (f" at {at}" if act != "Hold" else "")
        if e["glide"]:
            action += f" · Glide for {e['glide'] / 60:.1f}s"
        if s.get("mark"):
            action += " · Highlight " + esc(s["mark"])
        line = " ".join(l if isinstance(l, str) else l["caption"] for l in p["say"])
        title = s["title"].replace("\n", " ")
        transcript.append(f"[{a} – {b}]  {title}\n{line}")
        image = base64.b64encode((out / "proof" / f"{i}.jpg").read_bytes()).decode()
        articles.append(f'''<article><img alt="{esc(title)}" src="data:image/jpeg;base64,{image}"><section>
        <small>{i + 1:02} &nbsp; / &nbsp; {a} – {b} &nbsp; · &nbsp; {esc(s["tag"])}</small>
        <h2>{esc(title)}</h2><p>{esc(line)}</p>
        <div>{action}<br>{"Split view" if s.get("layout") == "split" else "Website"} · {z:.2f}× zoom · Focus at {x:.0%}, {y:.0%}</div>
        </section></article>''')
    page = (
        """<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>"""
        + brand
        + """ storyboard</title><style>
    *{box-sizing:border-box}body{background:#0f141b;color:#f6f7fa;margin:0 auto;padding:5vw;font:18px/1.5 "Segoe UI",sans-serif;max-width:1500px}
    small{font-weight:650;letter-spacing:.11em;text-transform:uppercase;color:"""
        + accent
        + """;font-size:13px}
    header{max-width:850px;padding:30px 0 44px}h1{font-size:clamp(36px,6vw,84px);line-height:1;letter-spacing:-.04em;margin:18px 0}h2{line-height:1.1;font-size:clamp(25px,3.2vw,43px);letter-spacing:-.04em;margin:10px 0}
    article{display:grid;grid-template-columns:52% 1fr;gap:4%;align-items:center;border-top:1px solid #ffffff26;padding:34px 0;break-inside:avoid}img{width:100%;border-radius:12px}div,footer{color:#a7b5c5;font-size:15px}footer{border-top:1px solid #ffffff26;padding:28px 0}
    @media(max-width:820px){article{display:block}img{margin-bottom:20px}}
    @media print{body{color:#151c25;background:white;font-size:11pt;padding:0}h1{font-size:34pt}header,article{padding:12pt 0}article{display:grid}small,div,footer{color:#395975}h2{font-size:16pt}}
    </style></head><body>"""
        + f"""<header><small>Production storyboard &nbsp; / &nbsp; {d["frames"] / 60:.2f} seconds &nbsp; / &nbsp; 1080p60</small>
    <h1>{brand}</h1><p>{esc(plan.get("story", ""))}</p><div>{esc(plan.get("purpose", ""))}</div></header>"""
        + "".join(articles)
        + """<footer>Original synthesized score and sound effects · English narration with Kokoro · Playwright capture · Frame-based camera timing · Skia and FFmpeg composite</footer></body></html>"""
    )
    (out / "storyboard.html").write_text(page, encoding="utf8")
    (out / "script.txt").write_text("\n\n".join(transcript), encoding="utf8")


def verify(out):
    d = get(out / "timing.json")
    take = get(out / "take.json")
    file = out / "showcase.mp4"
    info = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(file),
            ]
        )
    )
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    must(
        (
            v["codec_name"],
            v["width"],
            v["height"],
            v["avg_frame_rate"],
            v["r_frame_rate"],
            v["pix_fmt"],
        )
        == ("h264", 1920, 1080, "60/1", "60/1", "yuv420p"),
        "Wrong video profile",
    )
    must(
        (a["codec_name"], a["channels"], a["sample_rate"]) == ("aac", 2, "48000"),
        "Wrong audio profile",
    )
    must(
        60 <= float(v["duration"]) <= 90 and int(v["nb_frames"]) == d["frames"],
        "Timing mismatch",
    )
    must(
        abs(float(a["duration"]) - float(v["duration"])) < 0.05,
        "Audio duration mismatch",
    )
    srt = (out / "subtitles.srt").read_text(encoding="utf8")
    last = 0
    for x, y, line in d["subs"]:
        must(
            last <= x < y <= float(v["duration"])
            and f"{timestamp(x)} --> {timestamp(y)}\n{line}" in srt,
            "Invalid subtitles",
        )
        last = y
    must(last > float(v["duration"]) - 3, "Narration ended too early")
    must(len(take["events"]) == len(d["shots"]) and not take["preview"], "Wrong take")
    for s, e in zip(d["shots"], take["events"]):
        if s.get("expect"):
            must(e.get("verified") == s["expect"], "Missing interaction check")
    inspect = out / "decoded"
    inspect.mkdir(exist_ok=True)
    keys = sorted(
        set(
            [18, d["frames"] - 35]
            + [
                min(s["end"] - 16, s["hit"] + e["glide"] + 86)
                for s, e in zip(d["shots"], take["events"])
            ]
            + [s["hit"] + 3 for s in d["shots"] if s.get("click")]
        )
    )
    select = "+".join(f"eq(n\\,{f})" for f in keys)
    filt = (
        "blackdetect=d=0.18:pix_th=0.035,freezedetect=n=-65dB:d=2.7,select="
        + select
        + ",scale=480:270"
    )
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-y",
        "-xerror",
        "-nostats",
        "-hide_banner",
        "-i",
        str(file),
        "-map",
        "0:v",
        "-vf",
        filt,
        "-fps_mode",
        "vfr",
        "-q:v",
        "2",
        str(inspect / "%03d.jpg"),
        "-map",
        "0:a",
        "-af",
        "ebur128=peak=true:framelog=verbose,silencedetect=noise=-58dB:d=1.2",
        "-f",
        "null",
        "-",
    ]
    result = sp.run(
        cmd, check=False, capture_output=True, encoding="utf8", errors="replace"
    )
    log = result.stderr
    (out / "decode.log").write_text(log, encoding="utf8")
    must(result.returncode == 0, log[-1800:])
    loud = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])
    warnings = [
        l
        for l in log.splitlines()
        if re.search("freeze_start|black_start:|silence_start:", l)
    ]
    sheet = Image.new("RGB", (1440, 270 * ((len(keys) + 2) // 3)), "#0e1318")
    for j, f in enumerate(keys):
        with Image.open(inspect / f"{j + 1:03}.jpg") as im:
            sheet.paste(im, (480 * (j % 3), 270 * (j // 3)))
    sheet.save(out / "review.jpg", quality=94)
    storyboard(out, d, take)
    report = {
        "file": file.name,
        "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
        "width": v["width"],
        "height": v["height"],
        "fps": 60,
        "frames": int(v["nb_frames"]),
        "seconds": float(v["duration"]),
        "video": v["codec_name"],
        "audio": a["codec_name"],
        "audioSeconds": float(a["duration"]),
        "sampleRate": 48000,
        "channels": 2,
        "integratedLUFS": loud,
        "truePeakDBTP": peak,
        "captions": len(d["subs"]),
        "shots": len(d["shots"]),
        "clicks": sum("click" in s for s in d["shots"]),
        "verifiedStates": sum("verified" in e for e in take["events"]),
        "chromium": take["browser"],
        "browserErrors": take["errors"],
        "decoded": True,
        "sampledFrames": keys,
        "warnings": warnings,
    }
    put(out / "verification.json", report)
    print(json.dumps(report, ensure_ascii=False))
    must(-20 < loud < -12 and peak < -0.1, "Check the audio mix")
    must(not warnings, "Inspect decode.log for silence, black or frozen frames")
