# True Story Video Open

[Repository home](README.md) · [2.0.0-rc.6.1](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) · [简体中文](OPEN.zh-CN.md) · [Agent instructions](skills/true-story-video-open/SKILL.md) · [Try a case](skills/true-story-video-open/START-HERE.md) · [Changes](CHANGELOG.md)

**Graphics in RC.6.1** · Leave the frame open when a badge adds nothing. A display, graphic joke or title sequence can carry the whole film. [Try the cut with and without it](skills/true-story-video-open/references/direct.md#graphics-in-the-frame).

**Directing in RC.6** · Give a scene another reading without prescribing a look. [Compare two edits](skills/true-story-video-open/references/shot-tests.md#first-impressions) with one performance or withhold the ending for an initial impression. [Try another angle](skills/true-story-video-open/references/visual-routes.md#another-way-in) when the scene feels interchangeable.

Make short documentaries whose central claims an editor can trace to a record and whose timing another person can change. Start with a historical photo, a field recording, a transcript or an existing cut. Keep the uncertainty, the original take and the evidence locator.

Start without a subject. [Follow a record](skills/true-story-video-open/references/discovery.md), change direction when the evidence surprises you and [check for a repeat](skills/true-story-video-open/references/topics.md) when you have a real pitch. No quota, score or private history needed. An optional local register lets different sessions compare event summaries.

[![Liftoff at zero? Apollo 11 launch timing illustration](docs/media/open-preview.png)](skills/true-story-video-open/assets/apollo/CREDITS.md)

*What can you infer from the silence between two radio calls?* Try the 15-second [Apollo lesson](skills/true-story-video-open/assets/apollo/CREDITS.md) with NASA launch audio and a separate mission log. It runs offline. Zero paid API calls. For a different experience, follow a specimen across one page in the [silent logbook film](skills/true-story-video-open/assets/logbook/CREDITS.md). Both ship in the ZIP.

For a Chinese rewrite, supply the original copy and any lines that must stay intact. [The editing guide](skills/true-story-video-open/references/chinese-spoken.md) applies before synthesis, including for script-only work. Review a break in context and keep it when it does useful work. Good copy can come back unchanged. Text-only requests can stop before the recording notes. A separate [blind comparison guide](evals/narrative.zh-CN.md) is included in the source checkout.

## One sentence is enough

> Make me a true story I can retell to a friend. Pick the subject, make the film and leave me a copy I can edit.

Specify a stage to stop there. A complete film includes a viewing file and an independent edit ZIP. If you need a native project, name the editor in the same brief. The agent chooses how to tell the story and what it can actually show. A hosted voice, installation, private transfer or publication requires permission.

## Try the difficult part first

- [Compare two short performances](skills/true-story-video-open/references/quick-listen.md). One offline file switches between the line and its surrounding breath. The decision records the input and playback ranges. Audio decoding alone gives no listening verdict.
- [Try a shot with a real soundtrack](skills/true-story-video-open/references/shot-tests.md). Stage local layers, map an action to source samples, compare two edits at normal speed and reveal the disputed frames after choosing. The included move across a logbook needs no account.
- [Pick a visual method](skills/true-story-video-open/references/visual-routes.md). Check the subject is visible before it changes. Keep a quiet edit and a spoken one if each tells something different. Label baked shots and test the controls that remain.
- [Scale the work](skills/true-story-video-open/references/production.md). A new task starts without personal notes. Only a local opt-in can carry taste across jobs. A previous choice cannot authorize spending.

[RC.6 direction trials and checks](tests/RC6-VERIFICATION.md) · [How to migrate and roll back](docs/release-rc6.md) · [Earlier writing trials](evals/blind/README.md) · [Optional radio study](examples/radio/README.md)

For an offline blind read, run `python evals/blind/make_reader.py reader.html` from this source tree and open the new file. It shows the five Mandarin briefs and two anonymous answers apiece. [Try a new pair](evals/blind/README.md) or prepare separate answer sheets for agent reviewers. The reader is outside the skill ZIP.

## Use this release

Extract `true-story-video-open-2.0.0-rc.6.1.zip` to a new folder, or copy `skills/true-story-video-open` from this checkout. Keep that directory intact. Open `SKILL.md` in any agent that can read local files. Skill-aware clients can install the folder in their own skill directory. RC.2 through RC.6 share a canonical folder name. Keep the releases apart. Point the agent at the new file by path, or use a fresh client profile. Check `metadata.version` first.

- In Codex, use `$true-story-video-open` after discovery. In Claude Code, select the installed skill by its local name. A file-reading agent needs neither shortcut.
- To try without installing, ask the agent to follow the extracted `SKILL.md` and the [offline exercise](skills/true-story-video-open/START-HERE.md). Use a clean working directory and record the agent and tool versions.
- Do not install the whole multi-version tree for a first-use test. The original `true-story-video` and preview `true-story-video-v2` are preserved. Their entry points and tools are separate.

For a separate **Codex** preview, extract `true-story-video-open-rc6-2.0.0-rc.6.1.zip` into a fresh skills parent or use the canonical ZIP from this checkout with `python tools/install_preview.py path/to/true-story-video-open-2.0.0-rc.6.1.zip --parent PATH_TO_EXISTING_SKILLS_DIRECTORY`. This checks the archive against the checkout before creating `true-story-video-open-rc6`. Invoke `$true-story-video-open-rc6` explicitly. Existing directories are refused. The preview changes discovery metadata and two first-run guides. It leaves the scripts and all assets intact.

## A first render

Use Python 3.8+ with a suitable local FFmpeg. Commands below start at the repository root. Inside the unpacked skill, omit the first line. Choose a new output folder each time.

```sh
cd skills/true-story-video-open
python scripts/doctor.py --require demo
python scripts/render_demo.py ../demo-01
python scripts/check_edit_pack.py ../demo-01/liftoff.mp4 ../demo-01/edit.zip
python scripts/rebuild_cut.py ../demo-01/edit.zip ../demo-01/alternate.mp4 --caption-index 1
python scripts/check_evidence.py ../demo-01/source/evidence.json --frame 324
python scripts/doctor.py --require logbook
python scripts/render_logbook.py ../page-01 --language en
```

The English broadcast is original archive audio. The English graphic titles are part of the picture. Enable the selectable subtitle in a player. Choose `--language zh` at render time for Chinese. Both caption files travel in the separate ZIP. [Command reference](skills/true-story-video-open/references/formats.md)

The silent study is a different piece of work. Run it without subtitles once. Change a crop or the first shot's frame count in a copy of `source/assets/logbook/scene.json`. Rerender with `--assets PATH_TO_COPY` and confirm the timing and evidence index followed the change. [Film controls and source notes](skills/true-story-video-open/assets/logbook/CREDITS.md).

## Bring your own tools

| What you have | What to do |
|---|---|
| Files and a text-only agent | Draft a factual script, mark source locations, prepare pronunciation and edit notes. |
| A microphone, voice artist, local or hosted engine | Import the chosen take. [Check character, word or phrase times](skills/true-story-video-open/references/providers.md), or work without alignment. No voice vendor is selected by default. |
| Python and FFmpeg | Make sample-accurate edits, measure audio, verify an export, build a portable pack and try a caption replacement. Use the local shot tool for new assemblies, or keep the sources from your own renderer. |
| Another editor | Exchange a clean plate, stems, SRTs and an optional [OTIO cut list](skills/true-story-video-open/references/editors.md). Native controls require the authoring tool. |
| MotionHarness | Request a separate [Pro project](skills/true-story-video-open/references/motionharness.md). A successful digest check does not establish importability. |

## Contribute and compare

Read [contribution guidance](CONTRIBUTING.md), [agent evaluation](evals/README.md), [compatibility](COMPATIBILITY.md), [security and privacy](SECURITY.md) or the [release notes](CHANGELOG.md). The [original Pro guide](skills/true-story-video/references/motionharness.md) and [RC.1 test card](V2-TEST.zh-CN.md) remain available for comparison. Earlier gallery entries at [the showcase](index.html) use their original tools and credits.

[MIT](LICENSE) covers the original code and instructions. See [demo credits](skills/true-story-video-open/assets/apollo/CREDITS.md) for the NASA material and type artwork. Other examples have their own source notes. No voice, name or outside asset is licensed by this project's code license.
