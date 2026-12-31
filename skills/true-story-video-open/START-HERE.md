# First run · True Story Video Open

**2.0.0-rc.6.1** · [中文](START-HERE.zh-CN.md)

Extract the skill ZIP into a fresh folder. Keep `true-story-video-open` intact. Open [SKILL.md](SKILL.md) with any file-reading agent, or install the folder in a supported skill location. Use the client's own selection mechanism. RC.2 through RC.6 use this same directory name. To compare without overwriting it, open this extracted file by its full path in a fresh chat. In Codex, `$true-story-video-open` selects the installed canonical version. Verify `metadata.version` before testing.

## Start with one sentence

> Find me a true story. Let me hear a bit and show me where the key detail can be checked. Just the idea for now.

For a fresh batch, just ask for more. No setup required. [Optional private topic recall](references/topics.md) can be enabled for one account without importing files or personal taste.


> Make a short true story I will want to tell a friend. Pick the subject and give me something I can edit.

You can also request only an audition or specify your preferred editor. [Production choices](references/production.md) are for the agent.

## Give an agent this brief

> Read true-story-video-open/SKILL.md. Build the bundled Apollo short offline in a new directory. Deliver the MP4 and edit ZIP. In a different folder, using only that ZIP as media, change one visible subtitle and verify the change. Trace frame 324 to a primary record. Which interval can you actually measure from the broadcast? No network, paid services or changes to previous work. Tell me what you ran and which judgments are still open.

For a text-only agent, ask for a 55-word voice script based on [the source note](assets/apollo/CREDITS.md). Ask for the evidence locator separately. No audio generation, listening claims or simulated files.

## Run it yourself

From this folder, use Python 3.8+ (substitute `python3` or `py -3` where needed). The first three commands work without FFmpeg. For media, use FFmpeg on PATH, a local `imageio-ffmpeg` installation or an explicit `--ffmpeg PATH`. No account, network, system font or Python media library is needed with a suitable standalone FFmpeg binary.

```sh
python scripts/doctor.py
python scripts/check_evidence.py assets/apollo/evidence.json --frame 324
python scripts/analyze_pauses.py assets/gallop-natural/timeline.json --focus C12 --focus C38
python scripts/doctor.py --require demo
python scripts/render_demo.py ../demo-01
python scripts/check_edit_pack.py ../demo-01/liftoff.mp4 ../demo-01/edit.zip
python scripts/rebuild_cut.py ../demo-01/edit.zip ../demo-01/alternate.mp4 --caption-index 1
```

Expect a 15-second, 24 fps vertical MP4 with NASA launch audio. Enable soft subtitles in the player. English is first by default. Use `--language zh` to put Chinese first. Both SRTs, a clean plate, the assembly recipe, the voice stem, references and a cut-only OTIO are in `edit.zip`. Use a fresh output name for each revision. Compare one changed line with `--srt changed.srt`, or inspect a silent cut with `--silent --no-captions`.

## A different test with the sound off

```sh
python scripts/doctor.py --require logbook
python scripts/render_logbook.py ../page-01 --language en
python scripts/check_edit_pack.py ../page-01/logbook.mp4 ../page-01/edit.zip
python scripts/check_evidence.py ../page-01/source/evidence.json --frame 401
```

The 19-second logbook film works without an audio stream. Compare the designed plate with `source/picture/camera.mp4`. Copy `source/assets/logbook` and change one shot's `frames` in `scene.json`. Render to a fresh folder with `--assets PATH_TO_COPY`. Check the later cue times and final note. Try `72` → `84` frames on the opening shot. At 24 fps the last shot now starts at frame 342 instead of 330. Check frame 335 in both evidence files. It should move from the last shot to the preceding one. In `timeline.otio` the final video clip's `source_range.start_time.value` should now read 342. Cues 2–5 move by half a second. The first cue recalculates its entrance inside the longer shot. Inspect the first frame of the title reveal and the frame before the next word appears. Checking only the middle of a shot can miss a distracting flash. See [materials and edit controls](assets/logbook/CREDITS.md).

## Bring your own subject

Try [a new opening](references/story.md), rehearse one difficult transition with [picture and sound](references/craft.md), then review the result. The demos render these specific films. Your agent or editor makes the original work. Check `integrity`, `rebuild` and `content` in the pair report. Try one real edit on a copy. A pass cannot establish who spoke, how it sounded or whether the evidence warrants the conclusion.

See [commands and formats](references/formats.md) for custom inputs, [voice options](references/providers.md) for human or synthetic takes, [editor exchange](references/editors.md) for project limits and [source and rights notes](assets/apollo/CREDITS.md) before reusing any demonstration material. This release contains no paid-service connector or account credentials.

## One independent shot

[Stage a shot and compare two edits](references/shot-tests.md) · [Hear two takes](references/quick-listen.md). Try these inside a scratch copy. Preferences are off by default. See [production choices](references/production.md) to opt in, inspect, correct, disable or erase a separate private file.

```sh
python scripts/stage_scene.py assets/logbook/shot.json first.mp4
python scripts/review_moment.py first.mp4 --window 0 84 --out first.html
```

## When the pictures match but the story feels flat

> Keep the facts and the performance. Rethink the weakest scene. Choose the medium yourself.

Try a [first look without the ending](references/shot-tests.md#first-impressions) or an optional [change of viewpoint](references/visual-routes.md#another-way-in). The question generator has no access to your story or history.
