# Hand over a film another editor can change

The default finished-film delivery is an approved master MP4 beside a ZIP containing the editable production. “Show me the film first” sets the review and publication order. A request that explicitly limits delivery to the MP4, a pitch, a script or an audit sets a narrower scope.

## Keep the edit while making the film

Use names that suit the project and language. Put an editor's guide and `edit-pack.json` at the ZIP root (a single enclosing folder is also supported). Group the following material so it opens on a different computer.

| What goes in the ZIP | What the next editor must be able to do |
| --- | --- |
| Full-length, silent picture without burned dialogue subtitles | Add a new subtitle or dub on the same cut. Keep intentional evidence labels legible. Explain which titles are baked, supply editable artwork or a project for changeable titles, and indicate which sidecar to use for reassembly. |
| Approved full mix and a separate, time-aligned stem for each sound layer actually used | At timeline zero, solo narration, music, effects or sonification and hear the same timing as the master. Keep the applied gain/ducking or give its settings. Use the approved mix alone for normal playback. An intentionally silent film lists an empty audio group. |
| Editable captions, timed shot list and exact spoken or on-screen text | Reword one line, locate its shot, and find the source asset or editable graphic for that beat. Include each commissioned subtitle language. If the film has no captions, record how its titles or picture carry the story. |
| Cover, editable visual inputs, source and rights notes | Reframe a shot or replace an asset. Include the used image, recording, layered graphic or a regeneration source with relative paths. For rights-limited originals give the primary locator, credit, terms and retrieval steps, and record any effect on rebuilding offline. When claims depend on data, include the used rows or figure, units and transformation. |
| Assembly guide and, when relevant, release materials | Open a native project with its media relinked, or follow an editor-neutral timeline and import recipe. State canvas, frame rate, timeline zero, track order and export settings. For a distribution brief include the agreed cover crops, post copy, credits and a blank tracking sheet for the requested metrics. |

Take the clean picture and stems from the production timeline while they still exist. If recovering an older film, look for the actual approved edit, recording and mix. If only a flattened export survives, name which layers can actually be recovered and which edits would require rebuilding. Preserve the user's approved master. Put working media in the ZIP and use relative paths throughout. Include the files needed to open a native project or repeat a scripted graphic, and list any installable dependencies.

## Preserve a replaceable voice

For a new voiced production, keep the selected original take if it can travel, clean spoken text, exact sent text when it differs, source alignment when available, the cut voice stem and a brief take record. Include the actual voice/model and non-secret settings, pronunciation decisions, changed lines, edits with their timebase and purpose, listening status, remaining limits and instructions for a pickup. Label estimated boundaries. Keep filenames relative. Exclude secrets, account exports and rejected auditions. If raw audio cannot travel, give the rights limitation and the permitted substitute. For an old export, state exactly what survived. Skip this section for silent work.

Index the full-length timed stem in `audio`. Keep the unedited original take outside that collection. To verify one replacement, follow a difficult phrase from its clean text through the [source and edit clocks](formats.md), then listen to it in the stem and mix. Where relevant, test a deliberate pause as well as a spoken line. Record how the next editor can reproduce the timing without regenerating audio.

## Describe this cut

Create a UTF-8 `edit-pack.json`. Set `master_sha256` to the SHA-256 of the final MP4. The paths below illustrate one voiced film. Choose the actual names, formats and layers of the new film.

```json
{
  "master_sha256": "<64 hex digits from this master>",
  "guide": "EDIT.md",
  "picture": "picture/clean.mp4",
  "shots": "edit/shots.csv",
  "credits": "sources/credits.md",
  "cover": "covers/portrait.jpg",
  "visuals": ["sources/scanned-page.jpg"],
  "captions": ["captions/en.srt"],
  "audio": {
    "mix": "audio/approved.wav",
    "narration": "audio/voice.wav",
    "music": "audio/music.wav"
  }
}
```

List editable SRTs in `captions`, or `[]` when the film uses none. List at least one visual input, editable project or graphic in `visuals`. For a film with audible sound, `audio` lists `mix` plus the named source layers. A sole untreated layer may be the same file as the mix. For an intentionally silent film use `"audio": {}`. Include additional production files in the ZIP alongside those indexed here.

## Build with an explicit file list

For a new handoff use [edit-pack/1](../schemas/edit-pack.schema.json). Write `"schema":"edit-pack/1"` and the actual relative asset paths in your source manifest. Omit `master_sha256` at build time. The [pack builder](../scripts/build_edit_pack.py) calculates it, writes hashes for each included file and checks the result before saving. If an external Pro project belongs to the cut, also pass `--pro film.vmg`. A hash comparison certifies file identity only.

```sh
python scripts/build_edit_pack.py film.mp4 source/edit-pack.json film-edit.zip
python scripts/check_edit_pack.py film.mp4 film-edit.zip
python scripts/rebuild_cut.py film-edit.zip reopened.mp4 --caption-index 0
python scripts/rebuild_cut.py film-edit.zip revised.mp4 --srt changed.srt
```

Only named assets travel. Add `evidence` for a [source map](evidence.md) and `extras` for other explicit files such as a timeline, font notices and project dependencies. Do not include secrets, private takes, caches or material you lack permission to redistribute. The local reviewer supports stored or deflated, unencrypted ZIPs with portable names, up to 50,000 entries and 16 GiB unpacked. Reject aliases, unsafe paths and symbolic links. For larger jobs use a separate delivery plan and state the checks performed.

[Rebuild](../scripts/rebuild_cut.py) remuxes the plate with the approved mix and one selectable subtitle track. Use `caption_languages` for a parallel array of three-letter ISO 639-2 codes and `audio_language` for the spoken track. With a replacement SRT, set `--subtitle-language zho` or the corresponding language explicitly. Use `--audio-role narration` to solo a full-length voice track, `--silent` to omit audio or `--no-captions` to remove subtitles. It checks the selected files' hashes when present. Use the pair checker for the complete archive. Expect the source media to match, not byte-identical AAC between encoders.

## Optional source and project checks

For a new narrated pack, index the available voice materials in a top-level `voice_sources` object. Leave out roles that do not apply. A single-take example follows.

```json
{
  "voice_sources": {
    "take": "voice/delivery.mp3",
    "text": "voice/send.txt",
    "spoken": "edit/spoken.txt",
    "alignment": "voice/delivery.json",
    "timeline": "edit/timeline.json",
    "notes": "voice/notes.md"
  }
}
```

If the original comparison needed a delivery-tag vocabulary, preserve the same choice in an optional top-level `"alignment_controls": {"provider": "elevenlabs", "control_tags": ["half smile"]}`. Use either field or both. Include `voice_sources.take`, `.alignment` and `.text`. Up to 32 distinct literal labels are allowed. These are comparison hints, never a request to synthesize or an authorization to upload. The report echoes them under `voice_review` and warns. Compare the actual labels to the submitted text and listen. Do not whitelist a name, quote, number or missing word to force a match. See [alignment rules](formats.md).

An optional `voice_sources.recipe` references [voice-edit/1](../schemas/voice-edit.schema.json). Its clip paths resolve from the recipe's directory. List all takes as assets too. Declare it only for an unprocessed isolated narration WAV made from those exact cuts. Checking reconstructs the reference and compares decoded channels and sample counts with peak absolute error at most 0.0001. A mixed, gain-adjusted or time-stretched stem needs its own production review. For explicit inserts in a source timeline, include `audio.narration` so the checker can measure the intended silence.

The checker resolves each listed file, checks nonempty UTF-8 documents and decodes the raw take independently. If indexing character alignment, include the matching take and supply the actual sent text whenever available. Include a [single-speaker timeline](../schemas/timeline.schema.json) to check its frame count and duration against the master. See [timing examples](formats.md) and [中文旁白剪辑](narration.md). For multiple takes, keep the original segments and edit decisions with a guide, and index a final-frame timeline without implied source timing. Read the reported warnings. Correct paths alone do not verify the performance or the rights to reuse it.

For a commission including both a Pro file and an edit ZIP, finalize the .vmg first. Add its 64-digit hexadecimal SHA-256 as `pro_sha256` alongside `master_sha256`. Run `python scripts/check_edit_pack.py film.mp4 edit.zip --pro film.vmg` from the skill directory. This extra check catches a mismatched build. [Open, edit and render the delivered Pro file](motionharness.md) separately. The basic pair check still works on earlier packs without these fields.

## Test the delivered pair

1. Open the delivered master and check the key evidence shot. Run the [pair checker](../scripts/check_edit_pack.py) with Python and FFmpeg, supplying the **actual files that will be delivered**. The command below runs from the installed skill directory.

   ```sh
   python scripts/check_edit_pack.py "/path/to/film.mp4" "/path/to/film-edit.zip"
   ```

   The checker verifies the master digest, ZIP integrity, indexed files, picture timing, SRT timing, audio file durations and master audio continuity. Inspect warnings about overlapping captions. A timestamp jump over 2 ms or a master start/end mismatch beyond the one-frame policy fails the pair. `--ffmpeg` accepts an explicit executable path. It cannot judge which words are burned into an image or identify a voice mixed into a music stem.
2. Extract the final ZIP into a fresh directory. Use its guide to preview the clean picture, place the supplied mix at zero and enable the appropriate captions. Check opening, reveal and ending against the master. Toggle the captions or change one line. For a layered mix, solo a stem and check an entrance or deliberate silence. For a title-led silent film, change a title through the supplied editable material. Fix and repackage any missing dependency you can recover.
3. Deliver both links. Say what an editor can change, which elements remain baked or require an external source, and what you verified. Create documents and tracks only for work present in the film or requested in the brief.

## Read the three checks separately

Both build and check run these stages in order. A blocked stage leaves later stages at `not_run`. The builder uses DEFLATE level 6 for WAV and common text files and stores encoded media directly.

| Report | What a pass establishes |
| --- | --- |
| `integrity.status` | Manifest, master digest, available asset hashes, required files, durations and declared timing checks passed. For an older ZIP without asset hashes, check `asset_hashes_checked` and the rebuild warning. |
| `rebuild.status` | Reopening only the ZIP in a fresh folder produced a decodable MP4 from the plate, mix and first selectable subtitle when present. It does not exercise an editor's native project or regenerate graphics. |
| `content.status` | The decoded primary picture, first audio stream and first embedded subtitle track met the applicable rules below. A silent pair has `mix.status=not_applicable`. Check additional tracks, metadata, creative quality and rights separately. |

Check `measured.sample_aspect_ratio`. The reader reduces sample aspect ratios to a fraction, treating an unspecified `0/1` as square pixels. An unknown or changing ratio requires review. Different ratios can stretch identical frames and block delivery even with a review note.

The [comparator](../scripts/verify_content.py) matches zero-based frame positions and relative timestamps within 2 ms, then measures PSNR for every decoded frame. Any pixel difference reported by FFmpeg requires review. A changed plate that measures near-black throughout (at least 99% below luma 24 on each frame) or scores below 13 dB on at least 10% of frames fails. Inspect `first_frame`, `worst_frame` and `worst_s`. Compression and burned captions can change these readings.

Audio starts must agree within 2 ms. The comparison uses 48 kHz float PCM in channel order, without gain matching or time shifting. Each half-second window uses RMS difference divided by the louder RMS with a −60 dBFS floor. The overall ratio uses summed error energy and summed louder-window energy without that floor, taking the square root of their ratio. Ratios over 0.08 overall or 0.24 locally require review. Over 0.50 overall or 0.75 locally fails. Decoder padding after picture end is excluded. Check the half-second beginning at `mix.worst_s` and listen in context. These thresholds screen for mismatches. A subtle edit may fall within tolerance.

For caption reflow, a break between adjacent Han characters or common Chinese punctuation adds no artificial space. A break between English words is equivalent to a space. A missing word boundary remains a difference.

When the master has an embedded subtitle track, put its matching SRT first in `captions`. FFmpeg decodes the first subtitle track of each film to SRT. The checker compares cue text in order, ignoring simple styling and normalizing whitespace and Unicode, with 2 ms tolerance at each boundary. Inspect `soft_captions.first_cue` (one-based), `first_s` and the two time ranges. Changed, missing, extra or unreadable cues require review. A master without embedded subtitles has `soft_captions.status=not_applicable` and may still ship external SRTs.

For `content.status=review_required`, compare the flagged passage with the approved source. If `content.can_stage_for_review` is true, a new build may include `--review-note "Confirm the intended burned title on the master at 3.2 s"` to save a review copy. The note travels in the manifest. Exit 1 and top-level `status=failed` remain until the automatic checks pass. A hard mismatch or missing measurements cannot be waived. Preserve intentional variants and record manual approval separately.

### 中文验收

先看清单与时长，再看独立重建，最后核对画面、混音和首条软字幕轨。多语种交付时，把对应主片首轨的 SRT 排在清单首位。若主片只有外置字幕，可正常交付。命中 `review_required` 时按报告的帧号、字幕序号和秒点回看。主片有烧入字幕时，逐处确认差异是否只来自这层字。仅在允许留待复核时用 `--review-note` 写明原因，生成的复核包仍返回退出码 1。另行切换软字幕、改一句再回读，并独听各音轨。参见[中文试用](../START-HERE.zh-CN.md)和[旁白剪辑](narration.md)。
