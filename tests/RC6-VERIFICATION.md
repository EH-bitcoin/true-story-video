# RC.6 · Direction and limits

This page records local trials before publication. References to local tags and unpublished builds below describe that test environment. See the [public preview and checksums](https://github.com/EH-bitcoin/true-story-video/releases/tag/v2.0.0-rc.6.1) for distribution files and [comparison with v1.2.1](../CHANGELOG.md) for the separate delivery checks.

This candidate changes what an agent tries before locking a visual treatment. It ships a small optional rehearsal tool and two changes to the existing offline comparison page. It does not enforce shot counts, a medium, human subjects, novelty scores or reviewer approval.

## RC.6.1 · What belongs in the picture

The [repeatable briefs](../evals/direction.zh-CN.md#画面上的字与图形) live outside both install packages. Each writing trial began in a separate agent context. These are decisions on paper from a local development run. They do not predict other models, viewer preferences or an artistic success rate.

| Exercise | RC.6 | RC.6.1 |
|---|---|---|
| Eight seconds of woodcut before an archival photograph | Five of five added a fixed corner disclosure for the full drawing. One unaided control also did. | Five of five let the woodcut stand without the badge. Some used buckles and others the insole outline to let viewers spot the reversed boots. All five pushed closer, so this does not show greater diversity of camera ideas. |
| Ice scene with a supplied header, context already established | All three removed the header. | One removed both header and backing and checked the joins in the export. This case already worked in the control. |
| Transfer to three editorial problems | No paired control. | One more context kept a full-screen flip display, a requested mark and captions. It kept a qualification throughout a realistic simulated shot and proposed replacing an old plate and refreshing previews. These were plans only. |

The first five original decisions used “动画重现”, “动画复原”, “动画重现”, “动画复原” and “情景重现”. The unaided control used “木刻演绎”. A generic instruction to label any reconstruction gave designers a reason to stamp an obvious drawing. It was possible for an unaided agent to make the same choice. This trial does not isolate a single cause. A meaningful graphic, visible uncertainty, accessibility, attribution and a requested visual identity can all justify screen time.

### Offline verification

- The timing study originally carried its opening line through the countdown and result. The new test failed on the original renderer. The patch introduces the mission and date once. We rendered both preview packages from separate extractions with Chinese subtitles. At 24 fps the updated study retains its opening credit through frame 64. The upper band clears on frame 65 for the remaining 295 frames, confirmed on the decoded MP4. This timing and pixel check belongs only to the teaching example.
- All 360 frames in each version decoded. The PCM and extracted Chinese SRT matched across versions. We inspected frames 13, 134 and 332. The count, rocket drawing, voice waveform, measured interval and source remain visible at the intended beats. No listening or audience claim.
- Windows, Python 3.10.11. The default suite passed 123 tests and the separate native comparison suite passed 3. No skips. We repeated the release, preview and graphics tests after final English wording edits. The tested media code and assets match both final builds.
- Both ZIPs were built twice, unpacked and checked against the checkout or installer output. We checked relative links and anchors, ran each offline doctor and compared the local preview with the complete alias payload. The canonical installation, RC.5.2 source and installation and original RC.6 archives stayed byte-identical. No publication.

| Archive | Files | Links | SHA-256 |
|---|---:|---:|---|
| true-story-video-open-2.0.0-rc.6.1.zip | 91 | 190 | `7a3f5d780da65ea2f5d303d09835402945085177d5eb69fdb20fabc4cf9d161e` |
| true-story-video-open-rc6-2.0.0-rc.6.1.zip | 91 | 187 | `3f5a68c73f3a352937bc55cc49d7dbd10ae5e33673dcda9d84fd006e2d9ba756` |

## RC.6 · What the trials actually showed

The [briefs and replication notes](../evals/direction.zh-CN.md) stay outside both install packages. The local tests used 16 separate agent contexts. The first 15 began with no parent conversation. Each received the same two short tasks. The sixteenth did an independent silent exercise, then reviewed unnamed stills. Follow-ups reused contexts. These observations do not measure viewers or the probability of a particular response.

- Five no-skill answers put the rescue option at the edge of a cockpit view. Five RC.5.2 answers echoed a prior measuring gesture to cover a light. All five early RC.6 answers still used that gesture. Its timing varied. No group routinely disclosed the choice early in this explicit assignment. The actual earlier film did. A well-cued text exercise is easier than directing a complete film.
- In the silent task the groups retained the fixed reference and a second look. Similarity can serve a purpose. The same five RC.6 writers tried a different seeded question after drafting both scenes. All retained their picks. The questions generated alternatives, with no evidence that questions alone change selection.
- Fifteen follow-ups on a conditional promise all looked forward from the trailing vehicle. Five used the older release, five moved from the control to updated direction, five also received a seeded question before reading. These were not fresh contexts or a controlled causal estimate. With the final optional alternate rehearsal, the second group developed five alternatives including a reverse view, graphic distance, a material analogy, speech panels and a cut across scale. All five retained their original choice. This was an explicit exercise. It does not establish that a new session will elect to run it.
- The practical test used private copies of one existing procedural production under a common performance. We rendered three alternatives to a short original excerpt, two ways to stage the promise, and a separate silent, single-view piece. One independent agent saw eight chronological frames per take with no voice or ending. An unidentified light intrigued the reviewer but could read as a flare. A follow-up showed a legible aircraft and lost some tension. This was a review of stills with context on the second pass, not a blind motion or listening verdict.
- Earlier text trials influenced the next iteration. Historic releases were unchanged. No local film, private excerpt, user profile, audition result, generated storyboard or previous selection is distributed inside either skill ZIP.

## Technical run

Local Windows, Python 3.10.11, FFmpeg 9.0.2, Playwright 1.59.0, OpenTimelineIO 0.18.1, jsonschema 4.26.0. FFmpeg came from PATH. Test libraries were separate from the release. No new runtime dependency.

1. During development the default suite passed 120 tests, plus three native comparison tests. A later test exercised the optional alternate rehearsal. The final run used a new Python process for each test module in four concurrent workers. 121 tests under tests/ and three in evals passed. Zero skipped. The second count includes the earlier cases.
2. For a sequential repeat run `python -B -X utf8 -m unittest discover -s tests -v` and `python -B -X utf8 evals/test_native_compare.py`. For module isolation add `-p test_moment.py` or another single test filename to discovery. Browser tests need a local H.264-capable Chromium and Playwright. See [contributing](../CONTRIBUTING.md).
3. Each of the four private offline comparisons was opened in headless Edge. We exercised playback, seeking past the withheld point, note locking, seeing the full edit and the revealed mapping. In the three longer pairs the lead and full cuts had 240 and 465 frames. The last had 128 and 195. We compared decoded PCM in each pair, not just duration. The full cuts are embedded in the HTML. These pages separate first impressions, they do not conceal information from someone inspecting the file.
4. The standalone media samples were fully decoded. The four rescue clips were 524 frames at 24 fps each, the two closing clips 195 frames each. The procedural silent piece had 657 frames at 60 fps, including seven holds of eight extra frames. The trials did not generate new cloud speech, test a new NLE, render a feature-length remake or measure audience engagement.

## Build

Both packages were built twice with matching bytes. Paths include repeated local Markdown references. The canonical payload matched the source directory and the parallel payload matched the new local installation. Both passed isolated doctor runs requiring review_moment. A second installation was refused. RC.5.2 tag v2.0.0-rc.5.2 (719544c), its release files, working files and parallel skill were checked separately.

| Archive | Files | Links | SHA-256 |
|---|---:|---:|---|
| true-story-video-open-2.0.0-rc.6.zip | 91 | 182 | `ab17adc56f608274ae1f546872d18436396d2d589940e33a52a64fd5f5181c7a` |
| true-story-video-open-rc6-2.0.0-rc.6.zip | 91 | 179 | `358d5abce46e59075d9d5bb22f2a163526ee6c762e31416abed4a4d4a638e910` |

See [separate installation and rollback](../docs/release-rc6.md). No hosted release, clean multi-client activation trial or audience study was performed.
