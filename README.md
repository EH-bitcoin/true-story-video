# True Story Video

Give your agent a source, or ask it to find a true story. Write the narration, audition the hard lines and cut to the recording. Get a film you can watch and an edit you can change.

[Download v2.0.0](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video.zip) · [Release notes](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0) · [Finished films](https://eh-bitcoin.github.io/true-story-video/#films) · [User guide](OPEN.md) · [中文说明](README.zh-CN.md)

## Get started with True Story Video 2.0

For a night rescue, should the audience see the aircraft at once or find its blinking light in the dark? Try both cuts with the same narration. Open also adds topic checks, Mandarin script editing, blind listening and a comparison between the master and a rebuild from the edit ZIP.

Extract the standard ZIP, keep the `true-story-video` folder intact and ask your agent to read its `SKILL.md`. Alternatively, run the following command in your project directory.

```sh
npx skills add EH-bitcoin/true-story-video --skill true-story-video
```

> Use $true-story-video to pick a true story, write and audition the narration, then cut the pictures to the recording. Include an editable MotionHarness Pro project.

**Upgrading from 1.x?** The call stays `$true-story-video`. Back up the old directory, install the new version and check that `SKILL.md` reports `2.0.0`. To keep both versions, choose the [side-by-side build](https://github.com/EH-bitcoin/true-story-video/releases/download/v2.0.0/true-story-video-open-v2.zip) and explicitly select `$true-story-video-open-v2`. [Installation and rollback](docs/release-v2.md) · [Workflow comparison in Chinese](https://eh-bitcoin.github.io/true-story-video/docs/media/agent-flow-rc61.html) · [MotionHarness Pro](skills/true-story-video/references/motionharness.md)

[![Three frames from the Harvard Mark II logbook film. A handwritten 15:45 entry leads to a moth taped to the page.](docs/media/logbook.gif)](https://eh-bitcoin.github.io/true-story-video/)

**Can you find the bug?** In 1947, the Harvard Mark II team taped a moth into its logbook. The twelve-second film gives you the page, a clue and time to find the insect. The word *bug* was already in use for machine faults. [Watch the MP4](examples/logbook/film.mp4?raw=true) · [Download this film’s edit pack](https://github.com/EH-bitcoin/true-story-video/releases/download/v1.1.0/logbook-edit-pack.zip) · [Original record and image rights](examples/logbook/SOURCE.md)

## Finished films

Open a title to watch or download the film. All three have Mandarin narration by Yui and optional English subtitles.

| Film | Runtime | What to look for |
| --- | --- | --- |
| [The Sun’s record of 1021 · cinematic edition](https://eh-bitcoin.github.io/true-story-video/#viking-1021) | 72.8 s | Count 28 growth rings from the AD 993 carbon-14 spike to the bark. Three pieces of wood from Newfoundland give the same felling year. [Sources and credits](examples/viking-1021/SOURCE.md) |
| [DART’s last transmission · relaxed remaster](https://eh-bitcoin.github.io/true-story-video/#dart) | 63.6 s | The last two exposures are 0.963 seconds apart. A partial row marks exactly where the final transmission ended. [Sources and credits](examples/dart/SOURCE.md) |
| [Who moved the rocks in Death Valley? · Yui edition](https://eh-bitcoin.github.io/true-story-video/#death-valley) | 47.6 s | Two stones stay put while a third slides across four field photographs. [Sources and credits](examples/death-valley/SOURCE.md) |

## Try an offline example

Follow [the first-run guide](skills/true-story-video/START-HERE.md) to build a 15-second Apollo 11 short from the bundled recording or a silent film from the original logbook. Both exercises use Python 3.8+ and FFmpeg. A writing-only request works without them.

By default a finished film comes with an MP4 and an independent [edit ZIP](skills/true-story-video/references/edit-pack.md). To continue in MotionHarness, ask for a separate Pro project. The agent delivers a `.vmg` and reports which controls it verified after reopening it.

[Archived v1.2.1](https://github.com/EH-bitcoin/true-story-video/releases/tag/v1.2.1) · [RC.6.1 preview](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) · [All releases](https://github.com/EH-bitcoin/true-story-video/releases)

## Bring a filmable source

Found a public archive with a detail that changes the story? Open an issue with the primary link, the exact detail and a note on which image or recording an editor can use. Bug reports are welcome with a small reproducible clip or its media properties. [How to contribute](CONTRIBUTING.md)

The original instructions, code and editorial graphics are distributed under the MIT license. Each film’s source notes identify its third-party images, data and reuse terms. The demo page uses Instrument Serif under the SIL Open Font License. [MIT license](LICENSE) · [Logbook image credit](examples/logbook/SOURCE.md) · [Font license](docs/media/fonts/OFL.txt)
