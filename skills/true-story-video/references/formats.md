# Offline commands and interchange formats

[Short visual experiments](shot-tests.md) · [Local audition](quick-listen.md). Keep review excerpts separate from exchange media.

Run from the installed skill directory or call a script by its full path. Replace example paths. Pass new output names, especially when trying a recut. The CLI tools return UTF-8 JSON with `status`, `warnings` and `problems`. Exit 0 means the requested technical checks passed, 1 means invalid media/data or failed checks, and 2 means usage, unavailable dependency or I/O failure. Help prints text. Keep decoder warnings separate from human review. The scripts do not send, upload, synthesize speech or install software.

## Check the environment

```sh
python scripts/doctor.py
python scripts/doctor.py --require demo
```

Use Python 3.8 or newer. Substitute `python3` or `py -3` as appropriate. Media tools accept `--ffmpeg PATH`, otherwise search PATH and then an installed `imageio-ffmpeg`. To use a text-only agent, open [the workflow](../SKILL.md) and describe missing stages. A doctor report is capability discovery. Run the real job to confirm it.

## A. Bring a take

```sh
python scripts/normalize_alignment.py marks.json --text sent.txt --output normalized.json
python scripts/review_voice.py take.wav --alignment normalized.json --text sent.txt --fps 30000/1001 --loudness
python scripts/measure_loudness.py master.mp4
```

The [normalizer](../scripts/normalize_alignment.py) accepts direct or nested `alignment` character arrays named `characters`, `character_start_times_seconds` and `character_end_times_seconds`. It also reads `{"words":[{"word":"Look","start":0.1,"end":0.5}]}` or `{"segments":[{"text":"Look here.","start":0.1,"end":0.8}]}`. Output is [alignment/1](../schemas/alignment.schema.json) on the unedited recording's seconds. Convert millisecond or tick values using the provider's stated scale first. No time stretching or invented word times. Supply the matching UTF-8 sent text only when available. A different take needs different marks.

The [voice reviewer](../scripts/review_voice.py) accepts a take without either sidecar. With text, it checks the original spelling, exact segment joins and a limited normalization of whitespace, Unicode composition and recognized delivery tags. Removed words, changed digits, unrecognized bracketed facts and punctuation differences need reconciliation. A text match cannot confirm what was spoken. Check the final word if punctuation extends past the file. Sample peak and quiet windows locate listening points. [Loudness](../scripts/measure_loudness.py) uses the first audio stream, integrated LUFS and true peak in dBTP when FFmpeg supports EBU R128. The command measures without applying gain or assuming a platform target.

### Compare sent controls with returned marks

Use the same comparison options on both commands. They work offline and leave every segment and timestamp intact. For example, on a take sent with `[warmly]` and a custom `[half smile]` direction, run

```sh
python scripts/normalize_alignment.py marks.json --text sent.txt --provider elevenlabs --control-tag "half smile" --output checked.json
python scripts/review_voice.py take.wav --alignment checked.json --text sent.txt --provider elevenlabs --control-tag "half smile"
```

The default comparison keeps the earlier set of delivery cues such as `[pause]` and `[conversational]`. The optional provider setting also recognizes labels such as `[whispering]`, `[laughing]`, `[sighing]`, `[chuckle]`, `[chuckling]`, `[slowly]` and `[warmly]`. This local list makes no prediction about a model's response. Repeat `--control-tag` for each additional confirmed direction, using one to four ASCII words without brackets, up to 40 characters. Case is ignored. Keep dates, factual annotations and pronunciation notes out of that list.

For an edit ZIP carry the same vocabulary under [alignment_controls](edit-pack.md) in the manifest. Omit it for the default comparison.

Check `control_tags.sent` against `control_tags.aligned` when present. A returned tag may still have been read aloud. An omitted tag may have had no effect. Both need listening. A comparison that succeeds only after folding controls, spaces or Unicode composition reports `text_match: normalized`. If `[1945年]`, another unrecognized bracketed phrase, a digit or punctuation goes missing, the comparison fails at the first differing normalized character. Check against the original text before cutting.

### Read a partial audio report

Both review commands accept `--loudness`. A successful measurement keeps its numeric fields under `loudness` with `status: passed`. If unavailable, check `loudness.kind` and `loudness.reason`. Possible causes include `no_audio`, `empty_audio`, `silent`, `too_short` (under 400 ms), `below_gate` and `tool_error`. The standalone meter reports these fields at the top level. A missing number carries no loudness verdict.

When the extra measurement cannot finish, existing review findings, subtitle checks and extracted frames remain in the JSON. An existing failure such as a missing required track still exits 1. Otherwise the incomplete review exits 2 with `status: unavailable`. For an intentionally silent picture, omit `--loudness` and check the audio policy in the cut contract. A successful technical check still needs human review.

## B. Review pauses and place or replace speech

### Check a pause in the included English recording

From the skill directory, run these examples without an account or any new files.

```sh
python scripts/review_voice.py assets/apollo/countdown.mp3 --alignment assets/apollo/alignment.json --text assets/apollo/transcript.txt --min-ms 250 --long-ms 650
python scripts/analyze_pauses.py assets/apollo/timeline.json --focus call
```

Listen from “Ignition sequence start” through “Six.” The first command looks for low sample peaks in the recording. Background sound can keep `pauses` empty while the speaker is waiting. The second reads the edit's speech boundaries. After `call` the gap spans 20 frames at 24 fps, compared with 0.81 seconds between the original marks. The data leaves inserted frames unknown. Check the actual recording before attributing the gap to an edit. For a general performance check, see [voice direction](providers.md).

### Check a timeline or a single gap

```sh
python scripts/analyze_pauses.py assets/gallop-natural/timeline.json --focus C12 --focus C38
python scripts/assemble_voice.py timeline.json stem.wav --source original.wav --fade-ms 5
python scripts/analyze_pauses.py timeline.json --source original.wav --stem stem.wav
python scripts/assemble_voice.py assets/apollo/voice-edit.json excerpt.wav
```

For a partial brief, use only known edges. The first number is the exclusive end of the question. If the last audible frame is 161, enter 162. Leave unknown fields out.

```sh
python scripts/analyze_pauses.py --gap 162 202 --fps 30 --event-frame 185 --caption-frame 177 --source-gap 0.6
```

Here the caption arrives eight frames before the reveal. The spoken answer enters 17 frames later. Review the caption before changing audio. A 40-frame interval and an original gap of 0.6 seconds leave inserted frames unknown. `status` covers data validity. Read `warning_count` and `review_required` before accepting a timing recommendation.

Use [timeline/1](../schemas/timeline.schema.json) for one speaker. Frame 0 is inclusive and out points are exclusive. Positive numeric rates and fractional strings like `"30000/1001"` are accepted. `onset/offset` are heard speech, optional `a/b` are screen cues. `source_in/source_out` are seconds on one original. Omit both when unknown. `beats` locate an action relative to a gap. A negative caption lead relative to the event deserves a reveal check. See the [worked timing data](../assets/gallop-natural/timeline.json).

For a take with insertions only, record `extra_silence` as increasing pairs of original second and added frame count. Omitted means unknown, `[]` means known zero. The [assembler](../scripts/assemble_voice.py) rounds cumulative frame offsets on the native sample clock. It never deletes a long pause or trims overflow to fit. The final hold is separate. The [pause reviewer](../scripts/analyze_pauses.py) can test a declared insert on the isolated final stem, ignoring up to 5 ms at the edges. Its default peak ceiling is −60 dBFS. Do not declare intentional room tone as digital silence.

For trims, pickups or different sources use [voice-edit/1](../schemas/voice-edit.schema.json). Each clip names a recording relative to the recipe, an inclusive `in_sample`, exclusive `out_sample` and output `at_sample`. These are sample frames per channel. Order clips by placement without overlap. Use one sample rate and channel layout per assembly. Gaps and trailing space are zero filled. Edges have short linear fades by default. Set `fade_ms` or per-clip `fade_in` and `fade_out` explicitly. Keep the chosen value in the recipe for verification. See [the broadcast excerpt](../assets/apollo/voice-edit.json). Output is a new mono or stereo float32 WAV. Use separate stems for simultaneous speakers. For deliberate speed changes, render and mark the retimed source first.

## C. Review and hand off

```sh
python scripts/review_cut.py master.mp4 --contract cut.json --srt captions.srt --frames review-stills
python scripts/check_evidence.py evidence.json --frame 24
python scripts/export_otio.py source/edit-pack.json source/timeline.otio
python scripts/build_edit_pack.py master.mp4 source/edit-pack.json edit.zip
python scripts/check_edit_pack.py master.mp4 edit.zip
python scripts/rebuild_cut.py edit.zip review.mp4 --srt replacement.srt
```

See [cut/1](../schemas/cut.schema.json), [review tolerances](edit-room.md), [evidence links](evidence.md), [pack format](edit-pack.md) and [exchange limits](editors.md). A marker must be within the actual decoded picture. After a failed technical check, inspect `review_frames` and `skipped_markers`. Valid markers can still be extracted. For unusable media or an invalid contract, fix the reported cause first. Use separate contracts per film.

The schema files describe canonical documents. Scripts validate additional relationships (times, references, files). Existing unversioned cut, timing and edit manifests remain readable. An unknown explicit schema version is an error. Use [the offline exercise](../START-HERE.md) to try real inputs without a service.

## Before a story is selected

[Optional local catalogue draw](discovery.md) · [Scoped event lookup and migration](register.md). Neither step is needed for the media commands.
