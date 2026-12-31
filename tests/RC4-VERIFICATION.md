# RC.4 verification · 2.0.0-rc.4

[Scope and rollback](../docs/release-rc4.md) · [First-run trial](../evals/TEST.zh-CN.md)

## What the production trial tested

A fresh production agent chose a large group photograph after a topic check. A separate writer received a primary record about a pigeon. Neither received comparison answers. The remake retained the original project and inspected what had gone wrong. Creative comparisons used independent model editors, not human participants. Private productions, scores, voice tracks, rights-dependent source files and raw listener notes are outside the public archive.

## What failed first

In a voice-only comparison, both independent editors preferred the earlier takes of two stories. In the remake, the final question was left to the picture. The opening also required remembering multiple names. The second story explained the mechanism more clearly but entered slowly. Its shorter rewrite improved the second editor's ranking among new takes without overtaking the old performance. No inference about a model, voice provider or audience retention follows from this small trial.

The release now asks for one listening pass with no pictures, another in the intended medium and a competing opening if names obstruct the event. It keeps winning prior versions. A story deliberately completed by a visual action needs separate evidence that the viewer can find it. The listener need not hear the same result twice.

## What changed after the trial

- **A, full remake.** Recast the opening after two blind comparisons. Restored a physical setup for the recoil, moved the date contrast to a fixed camera cut and kept the tactile image of a hand on wood. The dark-room lighting, sleeve contour and contact shadow were reworked. The first low note pairs key and reaction. The last note answers without another line. A reviewer preferred the earlier mix alone, then changed the selection after comparing the pictures with both mixes. The old explanation of the vibration path remained easier to follow.
- **B, audio only.** Kept the independent long read, a shorter rewrite and a third read that incorporated the older work's advantages. The last version explains how air escaping from the ball triggers the shutter, then introduces the photograph before describing it. Its last reveal refers back to the opening. The audio-only review preferred this version. The final writer had seen earlier work, so this is an editorial revision, not an independent baseline.
- **C, new story.** A question the viewer can try with one finger led to a photograph, its printed key and a model of perspective. The point positions are illustrative. The archive counts and lengths came from the accompanying note. The subject check had access to project names only. A large camera move and the placement of the finger were revised.
- **D, first use.** Production used an early 76-file candidate. A separate fresh agent received only the 83-file distribution candidate and a one-sentence silent-film commission with local-only limits. It made a 456-frame original and a 468-frame revision at 24 fps. Changing the first shot moved the last shot's evidence start and OTIO cut from 330 to 342. The new caption track was also changed using the ZIP alone. All 468 picture frames and timestamps matched and both outputs remained silent. Two different optional camera tests decoded to 84 frames apiece. About 5 min 14 s, no paid work or user intervention. The machine already had Python, FFmpeg and media tools. An unnecessary attempt to supply a manual executable path failed. Autodetection worked. The only later package change corrected Markdown fences in the optional preferences example. All executable files and all media were identical. We also reran the extended checks and a clean 468-frame render from the corrected archive, replacing just the final subtitle from the separate edit ZIP. Decoded frames and timestamps matched the earlier independent trial.
- **E, reviewing fairly.** Dry performances were assigned neutral names, with opposing presentation orders for the first two reviewers. Their original individual peak caps left loudness differences. An early motion reviewer accidentally saw a container title. Preserve these observations as exploratory. The final audit used stripped titles, neutral file names, the same measured integrated loudness within each pair, a locked listening decision and a separate decision after images. The two film mixes were −20 LUFS each. Both spoken-only stories were −28 LUFS. Loudness changes were confined to assessment copies. A reviewer hearing the same material a second time is no longer a first-time viewer.
- **F, technical.** The new controls and old offline cases were exercised separately from audience questions. These were Windows tests of two real projects. No independent market or viewer metrics were collected.

## Artifacts and environment

Both installations were reproduced from the same allowlist. Only four entry files differ. Each includes 83 files. SHA-256 values for this build follow.

| File | Bytes | SHA-256 |
|---|---:|---|
| `true-story-video-open-2.0.0-rc.4.zip` | 1,299,889 | `3f1605cb7375a6729204965b91f34ca896e4a2e6db5721819e9ebd1086e15047` |
| `true-story-video-open-rc4-2.0.0-rc.4.zip` | 1,300,333 | `8e683d6bcb17bb16c5d397a42c3ed99962c4c5f3afd309c8566269a07477a724` |

- Windows, Python 3.10.11 and FFmpeg 9.0.2. `python -B -m unittest discover -s tests -v` ran 94 tests with no skips. One earlier run found a missing link while the verification record was pending. The full rerun passed after the target was created. `python -B tools/test_extended.py` passed 18 overlapping tests with local Chrome, Playwright, a JSON Schema reader and OpenTimelineIO 0.18.1. The H.264 playback test runs on a browser that can actually decode it.
- Clean Python `-I -S -B` on 3.8.20, 3.12.16 and 3.14.11 with the Windows FFmpeg 4.2.2 binary. Each ran the new doctor checks, logbook shot, first-look export and two excerpt preparation. These were targeted checks, not full matrix runs.
- [Native motion regression](../evals/README.md) has three separate tests including a deliberately repeated encoded frame. The first build of the diagnostic used an FFmpeg option absent in the newer binary. It now prefers frame passthrough and falls back only for an older option parser. In the new photo film, a first check detected 98 likely early samples. With independently chosen band limits the second diagnostic flagged 99. The delivered revision flagged none on either check. The first local offset trial showed a blank frame, motivating a full frame sweep. The 10 ms adjustment was specific to that project. A separate FFmpeg 4.2.2 check compared an 84-frame export to itself with zero error.

## Exercised handoffs

| Check | A | C |
|---|---|---|
| Native picture | 1080 × 1920, 25 fps, 1,544 frames | 1080 × 1920, 24 fps, 1,560 frames |
| Native controls read back | 104 instances, 33 captions, six stems | 55 instances, 35 captions, three stems |
| MotionHarness 0.3.1 CLI | Reopened in fresh directories, inspected, rendered full movie | Reopened in fresh directories, inspected, rendered full movie |
| Disposable edit | Changed cue 23 and timing, hid the hand inset, reframed evidence and muted speech, checked 291 frames | Changed cue 22 and delayed its start by eight frames, magnified shot 8 by 3%, muted speech, checked 108 frames and the return to the next shot |
| Independent ZIP | 123 listed assets checked, matching decoded picture, samples and soft subtitles | 41 listed assets checked, matching decoded picture and soft subtitles, relative audio error about 0.0100 |
| ZIP-only revision | One caption changed, voice-only reconstruction also tested | One of 35 captions changed and verified by extraction |

Hashes in the independent pack bind the selectable-caption movie and the native project. The publication movie contains rendered text. Its compression and lettering can differ. A separate non-caption comparison against each native export found no likely adjacent-frame offsets. Sound and text were checked independently. Prepared projects may need a network connection to restore locked dependencies. Unpack reported an unverified work-state flag. The evidence for use is the successful instance readback, edit, render and comparison.

Reviewers used original-speed audio segments, full decoded sequences, thumbnail sweeps and dense action frames. The offline screening page played both complete exports at 1× on local desktop Chrome. The player reported 1,544 and 1,560 decoded frames with zero drops during that run. This measures the player only. No person performed a controlled screening or operated the desktop timeline for these checks. No cross-client automatic discovery, third-party NLE import, macOS, Linux or physical phone result is claimed for this candidate. No external publication was performed.
