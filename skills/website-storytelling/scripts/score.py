import hashlib
import json
import math
import subprocess as sp

import numpy as np
import soundfile as sf
from base import FPS, RT, Path, get, helper, put, sys

SR = 48000


def timestamp(t):
    ms = round(t * 1000)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def voice(out, plan):
    import onnxruntime as ort
    from kokoro_onnx import Kokoro
    from scipy.signal import resample_poly

    actor = plan.get("voice", "af_heart")
    speed = plan.get("speed", 0.97)
    folder = out / "voice"
    folder.mkdir(exist_ok=True)
    engine = None
    parts = []

    def clip(text):
        nonlocal engine
        path = folder / (
            hashlib.sha256(json.dumps([actor, text, speed]).encode()).hexdigest()
            + ".wav"
        )
        if not path.exists():
            if not engine:
                opts = ort.SessionOptions()
                opts.intra_op_num_threads = 4
                session = ort.InferenceSession(
                    str(RT / "voice/kokoro-v1.0.int8.onnx"),
                    opts,
                    providers=["CPUExecutionProvider"],
                )
                engine = Kokoro.from_session(session, str(RT / "voice/voices-v1.0.bin"))
            x, sr = engine.create(
                text,
                voice=actor,
                speed=speed,
                lang="en-gb" if actor.startswith("b") else "en-us",
            )
            if (
                sr != 24000
                or not np.all(np.isfinite(x))
                or len(x) < 3200
                or np.max(abs(x)) < 0.02
            ):
                raise RuntimeError(f"Invalid voice clip for {text}")
            x = resample_poly(x, 2, 1)
            x[:320] *= np.linspace(0, 1, 320)
            x[-500:] *= np.linspace(1, 0, 500)
            sf.write(path, x, SR, subtype="FLOAT")
        return sf.read(path, dtype="float32")[0]

    shots = plan["shots"]
    for i, shot in enumerate(shots):
        lines = []
        for line in shot["say"]:
            spoken = line if isinstance(line, str) else line["spoken"]
            caption = line if isinstance(line, str) else line["caption"]
            a = clip(spoken)
            lines.append((caption, a))
        parts.append(lines)
        print("Voice", i + 1, round(sum(len(a) for _, a in lines) / SR, 2), flush=True)

    def layout(space):
        timeline = []
        subs = []
        pieces = []
        base = 0
        for i, (shot, lines) in enumerate(zip(shots, parts)):
            t = base / FPS + (0.82 if i == 0 else 0.33) + space * 0.35
            anchors = []
            for text, x in lines:
                pieces.append((round(t * SR), x))
                duration = len(x) / SR
                anchors.append(t)
                # Long lines divide near phrase boundaries, snapped to a low-energy syllable gap.
                units = text.split()
                if len(text) > 63:
                    split = min(
                        range(2, len(units) - 1),
                        key=lambda j: (
                            abs(len(" ".join(units[:j])) - len(text) / 2)
                            - (6 if units[j - 1][-1] in ".,?!" else 0)
                        ),
                    )
                    first = " ".join(units[:split])
                    mid = round(len(x) * len(first) / len(text))
                    starts = range(
                        max(0, mid - 11520), min(mid + 11520, len(x) - 1800), 360
                    )
                    edge = (
                        min(
                            starts,
                            key=lambda j: (
                                np.mean(abs(x[j : j + 1800]))
                                + 0.004 * abs(j - mid) / 11520
                            ),
                        )
                        / SR
                        + 0.018
                    )
                    subs.extend(
                        [
                            (t, t + edge, first),
                            (t + edge, t + duration, " ".join(units[split:])),
                        ]
                    )
                else:
                    subs.append((t, t + duration, text))
                t += duration + 0.23
            t += space * 0.65 + (0.95 if i == len(shots) - 1 else 0.18)
            end = math.ceil(t * FPS)
            event = round(
                (anchors[shot.get("cue", 0)] + shot.get("offset", 0.48)) * FPS
            )
            if (
                not base <= event < end
                or event + int(shot.get("glide", 0) * FPS) >= end
            ):
                raise ValueError("Move action earlier in " + shot["title"])
            timeline.append(
                dict(
                    start=base,
                    end=end,
                    hit=event,
                    **{
                        k: shot[k]
                        for k in [
                            "title",
                            "tag",
                            "layout",
                            "frame",
                            "glide",
                            "click",
                            "hover",
                            "mark",
                            "scroll",
                            "expect",
                            "url",
                            "static",
                            "wait",
                        ]
                        if k in shot
                    },
                )
            )
            base = end
        return base, timeline, subs, pieces

    frames, timeline, subs, pieces = layout(0)
    if frames < 60 * FPS:
        frames, timeline, subs, pieces = layout((61 - frames / FPS) / len(shots))
    if frames > 90 * FPS or sum(len(a) for _, a in pieces) / SR < 39:
        raise ValueError(
            f"Adjust script length. Current cut {frames / FPS:.1f}s, speech {sum(len(a) for _, a in pieces) / SR:.1f}s. Aim for 45–72 seconds of speech."
        )
    track = np.zeros(frames * 800, dtype=np.float32)
    for at, x in pieces:
        gain = min(0.79 / np.max(abs(x)), 0.119 / np.sqrt(np.mean(x * x)))
        track[at : at + len(x)] = x * gain
    sf.write(out / "speech.wav", track, SR, subtype="PCM_24")
    (out / "subtitles.srt").write_text(
        "".join(
            f"{k}\n{timestamp(a)} --> {timestamp(b)}\n{text}\n\n"
            for k, (a, b, text) in enumerate(subs, 1)
        ),
        encoding="utf8",
    )
    data = {
        "fps": FPS,
        "frames": frames,
        "shots": timeline,
        "subs": subs,
        "brand": plan["brand"],
        "accent": plan.get("accent", "#90dcfc"),
        "static": plan.get("static", False),
        "clock": plan.get("clock", True),
    }
    put(out / "timing.json", data)
    print(f"{frames} frames, {frames / FPS:.2f}s", flush=True)
    return data


def mix(out, data):
    from scipy.signal import butter, sosfilt

    fx = helper("cinematic-film", "build_sfx")
    n = data["frames"] * 800
    track = fx.Bed(data["frames"] / FPS + 0.02)
    music = fx.Bed(data["frames"] / FPS + 0.02)
    for i, s in enumerate(data["shots"]):
        at = s["start"] / FPS
        t = s["hit"] / FPS
        if not i:
            track.add(fx.impact(41), 0, 0.48)
        elif i == len(data["shots"]) - 1:
            track.add(fx.shimmer(72), at, 0.15)
        else:
            track.add(
                fx.whoosh(35 + i), at - 0.27, 0.19 if i % 2 else 0.12, (-1) ** i * 0.35
            )
        if s.get("click"):
            track.add(fx.click(79 + i), t - 0.024, 0.43)
        if s.get("glide"):
            track.add(fx.slide(47 + i), t, 0.13)
        if s.get("mark"):
            track.add(fx.pop(8 + i), t + s.get("glide", 0) + 0.51, 0.12)
    # Original stereo underscore in D major. Slow attack pads, felt keys, bass and brushed pulse.
    beat = 0.625
    chords = [
        [50, 57, 61, 64, 66],
        [45, 56, 59, 61, 64],
        [47, 54, 57, 61, 62],
        [43, 54, 57, 59, 62],
    ]

    def note(pitch, at, dur, amp, pan, soft=False):
        t = np.arange(int(dur * SR)) / SR
        p = 2 * np.pi * 440 * 2 ** ((pitch - 69) / 12) * t
        y = np.sin(p) + 0.24 * np.sin(2.003 * p) + 0.065 * np.sin(3.001 * p)
        if soft:
            y = 0.53 * y + 0.47 * np.sin(1.003 * p)
            y *= np.sin(np.pi * t / dur) ** 1.5
        else:
            y *= (1 - np.exp(-t * 95)) * np.exp(-4.8 * t / dur)
        music.add(y, at, amp, pan)

    for k in range(math.ceil(n / SR / beat / 4)):
        t = k * beat * 4
        c = chords[(k // 2) % 4]
        for j, pitch in enumerate(c[1:]):
            note(pitch, t, beat * 6, 0.125, [-0.62, 0.27, -0.19, 0.64][j], True)
        note(c[0] - 12, t, beat * 4, 0.48, 0)
        if k % 2 == 0:
            note(c[4] + 12, t + 0.005, beat * 4, 0.17, 0.2)
        for j in range(8):
            if j not in ([2, 5] if k < 2 or k % 8 == 7 else [0, 2, 3, 5, 7]):
                continue
            idx = (
                [1, 3, 2, 4, 1, 3, 4, 2] if k % 2 == 0 else [2, 1, 4, 3, 2, 1, 3, 4]
            )[j]
            note(
                c[idx] + (12 if j in (3, 5) else 0),
                t + j * beat / 2,
                beat * 2,
                0.117 if j % 2 else 0.16,
                (-1) ** j * 0.37,
            )
        if 1 < k < math.floor(n / SR / beat / 4) - 1:
            for j in (0, 2.5):
                u = np.arange(int(0.32 * SR)) / SR
                kick = np.sin(2 * np.pi * (53 * u - 1.9 * np.exp(-35 * u))) * np.exp(
                    -14 * u
                )
                music.add(kick, t + j * beat, 0.45)
            for j in (1, 3):
                music.add(
                    fx.hit(int(0.13 * SR), 1200, 4800, 0.028, k * 10 + j),
                    t + j * beat,
                    0.095,
                    0.11,
                )
    voice, _ = sf.read(out / "speech.wav")

    def normalize(x, rms):
        return x * (rms / max(0.00001, np.sqrt(np.mean(x**2))))

    voice = normalize(sosfilt(butter(2, 72, "high", fs=SR, output="sos"), voice), 0.103)
    duck = np.ones(n)
    for a, b, _ in data["subs"]:
        start = max(0, int((a - 0.18) * SR))
        end = min(n, int((b + 0.4) * SR))
        duck[start:end] = np.minimum(
            duck[start:end],
            np.interp(
                np.arange(start, end) / SR,
                [a - 0.18, a, b, b + 0.4],
                [1, 0.57, 0.57, 1],
            ),
        )
    score = normalize(music.buf[:, :n], 0.033)
    score *= duck * np.interp(
        np.arange(n), [0, SR * 0.55, n - SR * 2, n - 1], [0, 1, 1, 0]
    )
    foley = track.buf[:, :n]
    foley *= 0.19 / max(np.max(abs(foley)), 0.001)
    for name, signal in [
        ("music", score),
        ("effects", foley),
        ("sum", score + voice + foley),
    ]:
        sf.write(out / (name + ".wav"), signal.T, SR, subtype="FLOAT")
    sp.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-i",
            str(out / "sum.wav"),
            "-af",
            "loudnorm=I=-16:LRA=7:TP=-1.8,aresample=48000,apad,atrim=end_sample="
            + str(n),
            "-c:a",
            "pcm_s24le",
            str(out / "mix.wav"),
        ],
        check=True,
    )


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    voice(out, get(out / "plan.json"))
