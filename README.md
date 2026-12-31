# True Story Video

Turn a primary source into a short documentary with an AI agent. The skill gives the editor a question to open on, a detail the viewer can inspect, and a way to check the exported film.

[Finished films](https://eh-bitcoin.github.io/true-story-video/#films) · [Stable v1.2.1](https://github.com/EH-bitcoin/true-story-video/releases/download/v1.2.1/true-story-video.zip) · [All releases](https://github.com/EH-bitcoin/true-story-video/releases) · [Changelog](CHANGELOG.md) · [中文说明](README.zh-CN.md)

## Try True Story Video Open RC.6.1

For a night rescue, should the audience see the aircraft at once or find its blinking light in the dark? Try both cuts with the same narration. Open also adds topic checks, Mandarin script editing, blind listening and a comparison between the master and a rebuild from the edit ZIP.

[Download Open](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0-rc.6.1/true-story-video-open-2.0.0-rc.6.1.zip) · [Side-by-side ZIP](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0-rc.6.1/true-story-video-open-rc6-2.0.0-rc.6.1.zip) · [Release notes](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) · [Workflow diagram in Chinese](https://eh-bitcoin.github.io/true-story-video/docs/media/agent-flow-rc61.html) · [Open guide](OPEN.md)

```sh
npx skills add EH-bitcoin/true-story-video --skill true-story-video-open
```

> Use $true-story-video-open to pick a true story, write and audition the narration, then cut the pictures to the recording. Include an editable MotionHarness Pro project.

**2.0.0-rc.6.1 is a prerelease.** Choose the standard Open download for a first install. See [installation and rollback](docs/release-rc6.md) if you already have an Open build. The gallery and instructions for the stable release remain below.

[![Three frames from the Harvard Mark II logbook film. A handwritten 15:45 entry leads to a moth taped to the page.](docs/media/logbook.gif)](https://eh-bitcoin.github.io/true-story-video/)

**Can you find the bug?** In 1947, the Harvard Mark II team taped a moth into its logbook. The twelve-second film gives you the page, a clue and time to find the insect. The word *bug* was already in use for machine faults. [Watch the MP4](examples/logbook/film.mp4?raw=true) · [Download this film’s edit pack](https://github.com/EH-bitcoin/true-story-video/releases/download/v1.1.0/logbook-edit-pack.zip) · [Original record and image rights](examples/logbook/SOURCE.md)

## Finished films

Open a title to watch or download the film. All three have Mandarin narration by Yui and optional English subtitles.

| Film | Runtime | What to look for |
| --- | --- | --- |
| [The Sun’s record of 1021 · cinematic edition](https://eh-bitcoin.github.io/true-story-video/#viking-1021) | 72.8 s | Count 28 growth rings from the AD 993 carbon-14 spike to the bark. Three pieces of wood from Newfoundland give the same felling year. [Sources and credits](examples/viking-1021/SOURCE.md) |
| [DART’s last transmission · relaxed remaster](https://eh-bitcoin.github.io/true-story-video/#dart) | 63.6 s | The last two exposures are 0.963 seconds apart. A partial row marks exactly where the final transmission ended. [Sources and credits](examples/dart/SOURCE.md) |
| [Who moved the rocks in Death Valley? · Yui edition](https://eh-bitcoin.github.io/true-story-video/#death-valley) | 47.6 s | Two stones stay put while a third slides across four field photographs. [Sources and credits](examples/death-valley/SOURCE.md) |

## Make your first short with stable v1.2.1

Install with the open Agent Skills CLI from the directory where you want to use the skill.

```sh
npx skills add EH-bitcoin/true-story-video --skill true-story-video
```

For a manual install, unzip the release into a skill directory your agent reads. Keep `SKILL.md`, `references`, `assets`, `scripts` and `agents` together inside the `true-story-video` folder. In a file-based chat you can attach the folder and ask the agent to start at `SKILL.md`. [Download ZIP](https://github.com/EH-bitcoin/true-story-video/releases/latest/download/true-story-video.zip) · [Skills CLI](https://github.com/vercel-labs/skills)

Try this with the museum entry linked above.

```text
Use $true-story-video to make a short about the Harvard Mark II logbook.
Give the viewer a moment to find the moth in the original photograph.
Show how the handwritten entry identifies it. Deliver a playable MP4
and a separate editable production ZIP. Keep both local for review.
```

By default, a finished film comes as two files side by side. Play the MP4, then unzip the editing materials to change a subtitle, mute the narration or reframe a shot. The pack includes a clean picture, the sound layers used in the film, an editable timeline, covers, evidence and assembly instructions. You can still ask for just the script or just the MP4. An agent that can only write can deliver a timed handoff and identify the remaining render step. The local checkers use Python 3.8+ and FFmpeg. [Edit-pack contents and acceptance test](skills/true-story-video/references/edit-pack.md)

To continue editing in MotionHarness Studio, add “Also deliver an editable MotionHarness Pro project.” The agent supplies a third file, a separate `.vmg` in which you can retime a caption, adjust an evidence shot or mute a sound layer, and reports which edits it verified after reopening the file. [MotionHarness project handoff](skills/true-story-video/references/motionharness.md)

## Check a real export

From a clone of this repository, run the command against the included film.

```sh
python skills/true-story-video/scripts/review_cut.py examples/logbook/film.mp4 --contract examples/logbook/cut.json --srt examples/logbook/en.srt
```

The example produces a JSON report with **288 frames, 12 seconds and four English caption cues**. The film is intentionally silent. Add `--frames review-stills` to extract the marked moments into a new directory. For another film, supply its own settings or omit the contract to inspect the media as delivered. [Example contract](examples/logbook/cut.json) · [Chinese captions](examples/logbook/zh.srt) · [Configurable review tolerances](skills/true-story-video/references/edit-room.md#portability-and-tolerances)

| When you have… | What the agent can hand back |
| --- | --- |
| One surprising claim | A primary locator, a filmable question and a frame that repays it |
| An opening you already chose | A timed continuation with the chosen opening carried forward |
| A finished cut | A technical report and frames for checking the actual evidence |
| Audience data from a published short | A time-specific editing hypothesis and one change to test |

A separate shot record follows the earlier 85.12-second Parkes cut from a radio telescope to a kitchen. Its shot record distinguishes a measured pulse, a sound made from that measurement, and an optical photograph of a different astronomical source. [Parkes edit record](skills/true-story-video/assets/parkes.cut.json)

## Bring a filmable source

Found a public archive with a detail that changes the story? Open an issue with the primary link, the exact detail and a note on which image or recording an editor can use. Bug reports are welcome with a small reproducible clip or its media properties. [How to contribute](CONTRIBUTING.md)

The original instructions, code and editorial graphics are distributed under the MIT license. Each film’s source notes identify its third-party images, data and reuse terms. The demo page uses Instrument Serif under the SIL Open Font License. [MIT license](LICENSE) · [Logbook image credit](examples/logbook/SOURCE.md) · [Font license](docs/media/fonts/OFL.txt)
