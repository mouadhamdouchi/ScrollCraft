# Sources and licenses

## Files included in this repository

The companion skills come from exploraX (Moh4696). The upstream files retain their MIT terms. Each folder includes the copyright notice and license text. The local SKILL.md files add Windows runtime instructions.

| Directory | Source revision | Notice |
| --- | --- | --- |
| `skills/cinematic-film` | [cinematic-skill · bf43556](https://github.com/Moh4696/cinematic-skill/tree/bf435561c6203f90f971300efe952b68b5ec3417/skills/cinematic-film) | [MIT](skills/cinematic-film/LICENSE) |
| `skills/frame-capture` | [open-3d-skills · abb53d2](https://github.com/Moh4696/open-3d-skills/tree/abb53d2322de84e18c644c4fb43bbddd2cb6ca7e/skills/frame-capture) | [MIT](skills/frame-capture/LICENSE) |
| `skills/site-check` | [open-3d-skills · abb53d2](https://github.com/Moh4696/open-3d-skills/tree/abb53d2322de84e18c644c4fb43bbddd2cb6ca7e/skills/site-check) | [MIT](skills/site-check/LICENSE) |

The Sunfold page is an illustrative photography planner built for this test. The GIF is a silent, shortened capture of the test export. No stock footage, stock music or user project recordings are included. The score is synthesized locally and the sound effects use the upstream cinematic-film synthesizer. Credits for sample assets referenced by upstream examples remain in their original metadata.

## Software fetched by the installer

Binaries, models and package contents are downloaded separately. This repository contains [asset hashes](config/assets.json), [Python wheel hashes](config/requirements.lock) and [npm integrity values](config/package-lock.json). These packages have their own terms.

| Component | Source and licensing notes |
| --- | --- |
| Python | [CPython](https://www.python.org/psf/license/) via [python-build-standalone](https://github.com/astral-sh/python-build-standalone). See the distribution notices for bundled libraries. |
| Node and React | [Node.js](https://github.com/nodejs/node/blob/main/LICENSE) and [React](https://github.com/facebook/react/blob/main/LICENSE) include MIT-licensed code. Node also includes third-party components. |
| Browser automation | [Playwright for Python](https://github.com/microsoft/playwright-python) uses Apache-2.0. Chromium and WebKit distributions include separate notices. |
| Motion | [Remotion](https://www.remotion.dev/pricing) uses its own license. Check eligibility before installation for an organization. Using custom timing curves does not change the license on the installed npm package. |
| Encoding | [FFmpeg](https://ffmpeg.org/legal.html) via the [Gyan Windows essentials build](https://www.gyan.dev/ffmpeg/builds/). This build includes GPL components. Do not redistribute the runtime without reviewing its obligations. |
| Speech | [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) has Apache-2.0 weights. The [ONNX export and voices](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) are used with [ONNX Runtime](https://github.com/microsoft/onnxruntime), [phonemizer](https://github.com/bootphon/phonemizer) and [eSpeak NG](https://github.com/espeak-ng/espeak-ng). The speech stack includes GPL software. |
| Graphics and audio | [Skia Python](https://github.com/kyamagu/skia-python), [Pillow](https://python-pillow.org/), [NumPy](https://numpy.org/), [SciPy](https://scipy.org/) and [SoundFile](https://github.com/bastibe/python-soundfile) provide rendering, signal processing and audio I/O. |

ScrollCraft reads Windows fonts locally. No font files are committed. Confirm that you have permission to record and share the site, text, images, data and branding in a finished video.
