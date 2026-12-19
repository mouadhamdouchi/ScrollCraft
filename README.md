<h1 align="center">ScrollCraft</h1>

<p align="center"><strong>One prompt. One real workflow. A finished product film.</strong></p>
<p align="center">
  <a href="#installation"><img alt="Windows 11 x64" src="https://img.shields.io/badge/Windows_11-x64-2563eb?style=flat-square"></a>
  <a href="#quick-start"><img alt="Codex skill" src="https://img.shields.io/badge/Codex-skill-17202a?style=flat-square"></a>
  <a href="#exports"><img alt="MP4 at 60 FPS" src="https://img.shields.io/badge/MP4-60_FPS-147d68?style=flat-square"></a>
</p>

<p align="center">
  <a href="#installation">Install</a> · <a href="#quick-start">Try it</a> · <a href="#prompt-library">Prompts</a> · <a href="#how-it-works">Architecture</a> · <a href="#troubleshooting">Troubleshooting</a>
</p>

<p align="center">
  <img src="docs/sunfold.gif" alt="A recorded Sunfold session in Lisbon. A pointer switches from daylight to golden hour, then to blue hour. The coast changes color as the selected time updates." width="800">
  <br>
  <sub>Sunfold, an included demo site. This silent excerpt runs at 1.35× speed. The full export includes narration, captions, music and sound effects.</sub>
</p>

ScrollCraft gives Codex a Windows skill called **`$website-storytelling`**. Give it a URL or a local web project. Codex picks a task worth showing, writes the script, records the real interface and delivers an MP4 with a storyboard and subtitles.

In [Sunfold](examples/sunfold/index.html), the question is simple. A photographer has one evening in Lisbon. When should they arrive for a portrait? The recording follows the decision from the first click through the golden-hour selection and a twenty-minute setup allowance. The final screen gives the answer, **20:09**.

## Quick start

After [installation](#installation), paste one of these prompts into Codex. Replace the example address or path. The dollar sign selects the skill in **Codex chat**.

```text
$website-storytelling https://example.com
```

```text
$website-storytelling "C:\Projects\My Portfolio"
```

```text
$website-storytelling Show the most useful workflow in this project. Make it a LinkedIn demo.
```

The default job folder is `Videos\Website Storytelling\<timestamp>\`. Codex can use a separate workspace output folder when the host requires one. Look for `showcase.mp4`, `storyboard.html`, `script.txt`, `subtitles.srt` and `verification.json`.

## Features

| Stage | What happens |
| --- | --- |
| Discover | Chromium reads headings, visible copy, links and controls. Codex reviews the opening view, page bottom and relevant alternate states. |
| Write | Codex works backward from one verifiable outcome. It turns the script into a shot plan with actions, camera positions and expected UI states. |
| Record | Playwright moves the pointer, clicks, hovers and eases between scroll positions. A virtual clock advances animated pages one frame at a time. |
| Direct | The camera follows normalized focus points. Animated titles introduce each step. Outlines and click rings draw attention to specific controls. |
| Narrate | Local English Kokoro speech sets the timing. Each interaction can be placed relative to a spoken sentence. |
| Mix | A synthesized stereo score drops under speech. The mixer adds timed clicks, transitions and a final loudness pass. |
| Review | A preview catches framing and selector errors. The final check decodes both streams, checks duration and caption order, measures loudness and extracts review frames. |
| Protect the source | Static pages are served from a loopback origin. For framework projects the skill uses a running preview or a separate working copy. Production files stay outside the source tree. |

## Installation

### System requirements

| Requirement | Details |
| --- | --- |
| Operating system | Windows 11 x64 with 64-bit Windows PowerShell 5.1. Other systems have not been qualified. |
| Before installing | [Codex](https://developers.openai.com/codex/) with local skills enabled and [Git for Windows](https://gitforwindows.org/) with Git Credential Manager. Start a new PowerShell window after installing Git. |
| Repository access | Sign in to the GitHub account with read access to **mouadhamdouchi/ScrollCraft**. A private repository requires an invitation for each collaborator. |
| Connectivity | GitHub, Node.js, PyPI, npm and Playwright download servers during setup. Codex and live sites need their normal connections. |
| Storage | Allow several GB for downloaded tools, recordings and temporary frames. Long or animated sites take more space. |
| Runtime | The installer supplies Python, Node.js, Chromium Headless Shell, WebKit, FFmpeg, FFprobe, Remotion and Kokoro for the current Windows user. It uses Windows `curl.exe` and `tar.exe`. |

No separate text-to-speech API key or paid media service is needed. Codex usage is separate. **Check [Remotion licensing](https://www.remotion.dev/pricing) before installing for an organization.** The free license covers individuals and eligible teams of up to three people.

### One command for Windows

Open **Windows PowerShell** as your normal user. On a new computer with the prerequisites above, run this once.

```powershell
git clone https://github.com/mouadhamdouchi/ScrollCraft.git "$env:LOCALAPPDATA\ScrollCraft-src"; if ($LASTEXITCODE -eq 0) { powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\ScrollCraft-src\install.ps1" }
```

The command clones into `%LOCALAPPDATA%\ScrollCraft-src` and starts the installer only if Git succeeds. Complete GitHub's sign-in prompt if one appears. The execution policy switch applies to that PowerShell process only. Keep the checkout for [updates and removal](#maintenance).

<details>
<summary><strong>Step-by-step installation and first test</strong></summary>

1. Confirm that you can open the private repository in GitHub. Check the Git installation with `git --version`.
2. Clone to a new directory and enter it.

   ```powershell
   git clone https://github.com/mouadhamdouchi/ScrollCraft.git "$env:LOCALAPPDATA\ScrollCraft-src"
   Set-Location -LiteralPath "$env:LOCALAPPDATA\ScrollCraft-src"
   ```

3. Review [install.ps1](install.ps1) and the [pinned downloads](config/assets.json). Run the installer.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
   ```

4. Wait for the Python, browser, speech, motion and encoder checks. On success the installer copies four skills into `%CODEX_HOME%\skills`, defaulting to `%USERPROFILE%\.codex\skills`. The isolated runtime lives at `%LOCALAPPDATA%\ScrollCraft\runtime`. No global npm or Python packages are required.
5. Start a new Codex turn. Type `$website-storytelling` and your URL. If the picker is stale, reopen Codex.
6. Optionally run the included demo from the checkout without a live website.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tests\demo.ps1 -Preview
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tests\demo.ps1
   ```

   The preview uses sparse browser samples. The full test checks seven clicks, six UI outcomes, the encoded movie and the original demo's file hashes. Each run prints its own output folder.

</details>

## Prompt library

Paste a prompt into Codex and replace the address or project name.

<details open>
<summary><strong>Portfolio presentation</strong></summary>

```text
$website-storytelling Use this portfolio to introduce my work to a design lead. Open with the strongest finished project, then show the brief, one design decision and its result. Use only outcomes supported by the case study. Aim for 70 seconds.
```
</details>

<details>
<summary><strong>SaaS product demonstration</strong></summary>

```text
$website-storytelling https://example.com/demo — Follow one user from an empty dashboard to a useful insight. Use public sample data, demonstrate the filters and pause on the result. Avoid any action that saves or sends data.
```
</details>

<details>
<summary><strong>Startup promotional video</strong></summary>

```text
$website-storytelling Introduce this startup to a first-time customer. Start with the problem the product solves, show the shortest credible solution in the UI, then close on the existing call to action. Keep the voice warm and avoid unsupported claims.
```
</details>

<details>
<summary><strong>Hackathon project presentation</strong></summary>

```text
$website-storytelling Use the local demo at http://127.0.0.1:3000. Show the judges one complete working interaction. Identify what is implemented and what is sample data. Give the result a full beat before the closing title.
```
</details>

<details>
<summary><strong>Landing page showcase</strong></summary>

```text
$website-storytelling https://example.com — Make a quiet, design-led landing page tour. Hold on the hero, scroll through the product proof, open one FAQ and end on the main invitation. Use the brand's accent color.
```
</details>

<details>
<summary><strong>Vertical social video</strong></summary>

```text
$website-storytelling Make a portrait 9:16 social video of this project. Keep the complete desktop workflow visible, use short chapter titles and large English captions, and return both portrait.mp4 and the landscape master.
```
</details>

## How it works

```mermaid
flowchart TD
    A["URL or local project"] --> B["Survey the real page in Chromium"]
    B --> C["Codex writes the story and shot plan"]
    C --> D["Kokoro measures each spoken line"]
    D --> E["Playwright rehearses interactions"]
    E --> F{"Does the preview match the script?"}
    F -->|Revise shots| C
    F -->|Record| G["Full browser capture"]
    G --> H["Remotion timing and Skia composition"]
    D --> I["Speech, original score and effects"]
    H --> J["FFmpeg encodes the MP4"]
    I --> J
    J --> K["Decode, measure and review"]
    K --> L["Master, storyboard, captions and report"]
    L --> M["Optional portrait version"]
```

The driver is a Codex skill. Codex interprets the page and writes a plan for that site. The Python commands run a specific plan. A bare terminal URL does not generate a story by itself.

| Component | Role |
| --- | --- |
| [website-storytelling](skills/website-storytelling/SKILL.md) | Coordinates the job, selects a useful workflow and guides review. |
| [site-check](skills/site-check/SKILL.md) | Supplies the page probe for overflow, canvas and browser diagnostics. Its standalone checks also support WebKit. |
| [frame-capture](skills/frame-capture/SKILL.md) | Supplies the frame clock, scroll easing and local server with HTTP range support. |
| [cinematic-film](skills/cinematic-film/SKILL.md) | Supplies sound synthesis for timed interaction cues and scene transitions. |
| Playwright and Chromium | Load a fresh browser session and record the site. |
| Kokoro ONNX, NumPy and SciPy | Generate English narration and synthesize a stereo backing track. |
| Node.js, Remotion and Skia | Calculate animation curves and draw each frame with camera movement, titles, highlights and captions. |
| FFmpeg and FFprobe | Encode H.264/AAC, measure levels, check timing and decode the finished file. |

## Customize the film

Describe the audience, moment to highlight, pacing and final format in your prompt. Codex writes the job's `plan.json`. You can leave the file untouched. The [Sunfold plan](examples/sunfold/plan.json) and [production guide](skills/website-storytelling/references/production.md) show the full schema.

| Control | Example | Effect |
| --- | --- | --- |
| Voice and pace | `"voice": "af_heart", "speed": 0.97` | Select a bundled voice and adjust reading speed. |
| Accent | `"accent": "#FFB77B"` | Set the highlight color and title accents. |
| Camera | `"frame": [0.50, 0.45, 1.12]` | Focus at 50% from the left and 45% from the top with a 1.12× peak zoom. |
| Interaction timing | `"click": "#gold", "cue": 1, "offset": 0.2` | Click 200 ms into the second sentence of the shot. |
| Scroll | `"scroll": "#results", "glide": 2.2` | Ease toward the element over 2.2 seconds. |
| Evidence | `"expect": ["#summary", "Lisbon"]` | Stop the take when the expected text is missing. |
| Capture mode | `"static": false, "clock": true` | Advance the virtual clock throughout the shot. Enable static holds only for settled pages. |

<details>
<summary>Inspect a job or reproduce a render</summary>

Each job contains browser state reports, captured frames, voice clips, a timing map, audio stems and preview images. Treat the folder as private. It may contain a site's text, URLs and data.

If an encode fails after capture, ask Codex to retry using the same job. The [driver](skills/website-storytelling/scripts/story.py) supports `survey`, `preview`, `build`, `reuse` and `verify`. Reuse requires an unchanged plan. For a new edit, generate a fresh take. The optional [portrait helper](skills/website-storytelling/scripts/portrait.py) checks the landscape file against its verification hash first.

</details>

## Exports

| Output | Picture | Sound and timing |
| --- | --- | --- |
| `showcase.mp4` | 1920 × 1080, 16:9 | 60 fps, 60–90 seconds, H.264 and stereo AAC at 48 kHz |
| `portrait.mp4` on request | 1080 × 1920, 9:16 | Same duration and audio as the master, with a new title and caption layout |
| Supporting files | HTML storyboard, TXT script, SRT captions, JPG review sheet | JSON verification report |

The master includes burned-in subtitles. Use the SRT for accessibility or editing and avoid adding a second visible caption layer. No watermark is added. Portrait mode fits the desktop recording onto a vertical canvas. It does not record a phone interface.

## Maintenance

From a PowerShell window, enter the checkout created during installation.

```powershell
Set-Location -LiteralPath "$env:LOCALAPPDATA\ScrollCraft-src"
```

| Task | Command |
| --- | --- |
| Update from the private repository | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\update.ps1` |
| Reinstall dependencies and check the result | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Repair` |
| Preview removal | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1 -WhatIf` |
| Uninstall the managed runtime and skills | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1` |

Updates require a clean checkout on `main` and fast-forward only. Modified skills are protected. To preserve and replace an earlier installation, use `install.ps1 -BackupExisting` and keep the printed backup path. Uninstall leaves your checkout, backups and generated videos alone. Use `-KeepCache` to retain verified downloads.

## Project structure

```text
ScrollCraft/
├── install.ps1                  Per-user installation
├── update.ps1                   Fast-forward update and reinstall
├── uninstall.ps1                Managed removal
├── config/                      Download hashes and dependency locks
├── docs/sunfold.gif             Silent demo excerpt
├── examples/sunfold/            Static demo and complete shot plan
├── scripts/                     Setup helpers and runtime checks
├── skills/
│   ├── website-storytelling/    Codex instructions, references and pipeline
│   ├── cinematic-film/
│   ├── frame-capture/
│   └── site-check/
└── tests/demo.ps1               Reproducible browser-to-MP4 test
```

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| Git reports “Repository not found” or 403 | Accept the invitation. Confirm Git Credential Manager is using the invited account. Never paste a token into the command. |
| Git says the destination already exists | If it is your ScrollCraft checkout, use the update command. Keep unrelated directories untouched. |
| A checksum or browser download fails | Check network access, disk space and any proxy restrictions. Retry the installer. Never disable verification. |
| An existing skill blocks setup | Review the named folder. Use `-BackupExisting` to save a copy and install this version. |
| The skill is missing in Codex | Start a new turn and check that the installer and Codex use the same Windows user and `CODEX_HOME`. |
| A browser or audio module fails to start | Run a repair. Check the first error, including any missing Windows runtime DLL, before retrying. |
| The site opens but an interaction fails | Check the fresh profile for consent overlays, changed labels or access requirements. Ask Codex to revise the shot and preview again. |
| A shot is blank, frozen or clipped | Review `preview.jpg`. Reduce zoom, avoid static holds on animated content or try the real-time clock fallback. |
| The movie is too short or long | Ask Codex to change the spoken script. Runtime is measured from actual audio, so word counts are approximate. |

## Frequently asked questions

<details>
<summary>Does this change my website?</summary>

The skill keeps the source tree read-only. For a project that needs a server, it uses an existing preview or a separate staged copy. Browser interactions still make real requests. Prefer a public demo or sample account with safe, reversible actions.

</details>

<details>
<summary>Does the video leave my computer?</summary>

The renderer, speech engine and mixer run locally. The workflow does not upload the final movie. Codex still processes the prompt and relevant context, and visited sites receive browser traffic. Do not use sensitive production data in demos.

</details>

<details>
<summary>Can friends install it from the link?</summary>

Only after they have read access to this private repository. The installation command contains no credentials. They sign in to GitHub themselves.

</details>

<details>
<summary>Can I change the music or bring my own footage?</summary>

The standard recipe synthesizes a backing track and records the supplied website. Custom tracks and edited external footage require a separate workflow. The skill does not provide a stock library or clear rights to site assets.

</details>

## Known limitations

- The recording profile blocks WebSockets, service workers and non-read HTTP methods by default. Login-only views, dashboards requiring POST queries, anti-bot screens and cross-origin flows can prevent a shot.
- A virtual clock helps frame pacing. Media without reliable seeking, live streams, independently timed animations and unusual scroll libraries may need a different shot.
- Only the export profiles above are implemented. Exact running time, every site's animation behavior and a particular render speed are not guaranteed.
- Codex still needs access to the website or project. The installer does not create accounts or supply credentials.

## Roadmap

Ideas under consideration, with no promised delivery dates.

- Native phone viewport capture with touch gestures.
- Shorter cuts for 15- and 30-second campaigns.
- Additional narration languages and pronunciation controls.
- Reusable brand profiles and configurable music stems.

## Contributing

Invited contributors can start with [the contribution guide](CONTRIBUTING.md). Include a reproducible test and keep private recordings and machine-specific files out of commits.

## License and acknowledgments

ScrollCraft is a private project. See [the copyright notice](LICENSE) and [third-party acknowledgments](THIRD_PARTY.md). Thanks to exploraX for the MIT-licensed [Cinematic Skill](https://github.com/Moh4696/cinematic-skill) and [Open 3D Skills](https://github.com/Moh4696/open-3d-skills).

**Author** · [Mouad Hamdouchi](https://github.com/mouadhamdouchi)
