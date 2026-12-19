"""Reframe a verified landscape job for vertical playback with readable captions."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from base import RT, get, put


def clock(t):
    cs = round(t * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def clean(value):
    return " ".join(
        value.translate(str.maketrans({"\\": "/", "{": "(", "}": ")"})).split()
    )


def layout(data):
    accent = bytes.fromhex(data["accent"].lstrip("#"))[::-1].hex()
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
    ]
    for name, size, color, thick in [
        ("Caption", 55, "ffffff", 0),
        ("Title", 79, "ffffff", -1),
        ("Brand", 37, accent, -1),
    ]:
        lines.append(
            f"Style: {name},Segoe UI,{size},&H00{color},&H00FFFFFF,&H7008101A,&H99000000,{thick},0,0,0,100,100,0,0,1,1,0,5,75,75,0,1"
        )
    lines += [
        "",
        "[Events]",
        "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text",
    ]

    def title(start, end, style, y, text, fade):
        effect = f"{{\\pos(540,{y})\\fad({fade},{fade})}}"
        lines.append(
            f"Dialogue: 0,{clock(start)},{clock(end)},{style},,0,0,0,,{effect}{clean(text)}"
        )

    title(0, data["frames"] / 60, "Brand", 316, data["brand"].upper(), 200)
    for shot in data["shots"]:
        title(shot["start"] / 60, shot["end"] / 60, "Title", 474, shot["title"], 160)
    for start, end, text in data["subs"]:
        title(start, end, "Caption", 1410, text, 45)
    return "\n".join(lines) + "\n"


def portrait(job):
    video = job / "showcase.mp4"
    report = get(job / "verification.json")
    if (
        not report["decoded"]
        or report["warnings"]
        or report["sha256"] != hashlib.sha256(video.read_bytes()).hexdigest()
    ):
        raise ValueError("Run story.py verify on the landscape job first.")
    data = get(job / "timing.json")
    (job / "portrait.ass").write_text(layout(data), encoding="utf8")
    # The landscape template reserves the last 92 pixels for captions and progress.
    # Preserve the entire site, replace the caption rail and keep the original AAC.
    graph = (
        "[0:v]split=2[bed][site];"
        "[bed]scale=108:192:force_original_aspect_ratio=increase,crop=108:192,"
        "gblur=sigma=16,eq=brightness=-0.20:saturation=0.68,"
        "drawbox=c=0x09131E@0.75:t=fill,scale=1080:1920,setsar=1[back];"
        "[site]crop=1920:988:0:0,scale=1080:556:flags=lanczos,setsar=1[ui];"
        "[back][ui]overlay=0:668,ass=portrait.ass,format=yuv420p[out]"
    )
    ff = RT / "bin/ffmpeg.exe"
    target = "portrait.mp4"
    subprocess.run(
        [
            ff,
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-i",
            video.name,
            "-filter_complex_threads",
            "3",
            "-filter_complex",
            graph,
            "-map",
            "[out]",
            "-map",
            "0:a",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "5",
            "-crf",
            "17",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            target,
        ],
        cwd=job,
        check=True,
    )
    info = json.loads(
        subprocess.check_output(
            [
                RT / "bin/ffprobe.exe",
                "-v",
                "error",
                "-show_streams",
                "-of",
                "json",
                target,
            ],
            cwd=job,
        )
    )
    v, a = info["streams"]
    if (
        v["width"],
        v["height"],
        v["avg_frame_rate"],
        int(v["nb_frames"]),
        v["codec_name"],
        a["codec_name"],
    ) != (1080, 1920, "60/1", data["frames"], "h264", "aac") or abs(
        float(v["duration"]) - float(a["duration"])
    ) > 0.05:
        raise RuntimeError("Incorrect portrait timing or codec")
    subprocess.run(
        [ff, "-v", "error", "-xerror", "-i", target, "-f", "null", "-"],
        cwd=job,
        check=True,
    )
    subprocess.run(
        [
            ff,
            "-v",
            "error",
            "-y",
            "-i",
            target,
            "-vf",
            "fps=1/7,scale=270:480,tile=5x2",
            "-frames:v",
            "1",
            "portrait-review.jpg",
        ],
        cwd=job,
        check=True,
    )
    summary = {
        "file": target,
        "width": 1080,
        "height": 1920,
        "fps": 60,
        "frames": data["frames"],
        "seconds": float(v["duration"]),
        "decoded": True,
        "sha256": hashlib.sha256((job / target).read_bytes()).hexdigest(),
    }
    put(job / "portrait-verification.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    portrait(Path(sys.argv[1]).resolve())
