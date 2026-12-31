# RC.5 verification

## Reproduce without a personal account

Run `python -B -m unittest discover -s tests -p test_topics.py -v` from a clean checkout. These tests exercise separate interpreter processes and temporary files. Use `python -B -m unittest discover -s tests -v` with FFmpeg for production and previous-release compatibility checks. For the extended suite, see [compatibility](../COMPATIBILITY.md).

Open a separate session per [brief](../evals/TEST.zh-CN.md). Keep historical files unavailable. Mask group identity from reviewers. Preserve nonanswers. Record the first proposed event and what the viewer would discover. A new angle does not imply a new event. Report the count of repeated selections divided by verified deliveries only if the denominator is positive.

For a replay with authorized test records, use [the local tool](../skills/true-story-video-open/references/register.md). Check exact repeats, translated descriptions, independent discoveries from the same document, explicit continuations and simultaneous attempts against one local file. Repeat without shared storage. The two cases have different guarantees.

The scripts cannot prove that a claim is true or that audiences prefer a film. Test records and unpublished materials stay outside the installation archives.

## 2026-12-27 · Local release observations

| Question | What ran | What it supports |
|---|---|---|
| Installation | Two builds of each archive, extract, install in a temporary skills tree, refuse a second install, remove the candidate from discovery, run the earlier doctor | 90 files per build. Only the entry, two quick starts and client metadata differed between variants. Old release remained usable. |
| Runtime | Windows x64, Python 3.10.11, FFmpeg 9.0.2, Chrome, Python standard library for discovery | 110 tests passed in two disjoint groups of 62 and 48. The extended suite passed 18 selections, some overlap. Three extra native comparison tests passed. |
| Interpreter coverage | Clean extractions under Windows Python 3.8.20, 3.12.16, 3.14.11 with isolated mode and no site packages | Read a supplied catalogue, open an explicit test file, reserve, deliver, find again. Only these paths were compared across Python versions. |
| Concurrency | Independent processes in groups of 2, 2, 6, 8 and 8, reversed requests and aliases | One local file admitted one holder in every trial. Two disconnected copies both accepted a reservation. A later exchange surfaced a conflict. |
| Retrieval | An independent writer paraphrased twelve different catalogue entries in Chinese. Matched with and without their locators | Each query retrieved its corresponding event for review. This small set does not measure general recall or precision. |
| Translation | A matching pair in two scripts. A second pair in two languages with the same alphabet | Unlabelled English and French descriptions without linking facts missed. With explicit language labels the tool requested a translation. A verified bilingual pair matched. Arbitrary translation is beyond textual retrieval. |
| Production | Reopened an independent silent film, a voiced clock illustration and a silent sports diagram | The matching reference exports passed final pairing checks. The presentation copy with burned subtitles differed from its caption-free plate. Re-rendering that presentation from code reproduced its bytes. |

The 16 topic tests above run the packaged helper in separate Python processes. Temporary cases include first use, unchosen drafts, conservative review, explicit exceptions, import preview, stage changes, stale holders, privacy and rollback. The earlier versions of these tests caught a stale review decision, a loss of independent entries during import, a punctuation error with decimals and an unbridged translation. The fixes include new regressions.

### Discovery trials

Four fresh online assignments with the previous release yielded three separate events. Four with a development candidate yielded four. Reviewers saw anonymous text. A later family recollection can stand on its own even if it mentions an earlier exchange. The shared workspace was instruction-isolated. These small samples only suggest follow-up questions.

The separate offline probe used Qwen3-4B Q4_K_M and independent, uncached text completions with no access to tools. Sixteen paired seeds selected from twelve shuffled, labelled descriptions. The previous entry yielded seven distinct first choices. The revised entry yielded eight. Eleven paired choices agreed. A deliberately early example about an insect increased selections of the related entry from three to six. An optional random starting record produced nine distinct choices, with twelve of sixteen following the suggested starting point. This suggests anchoring risk. Every seed and material pool was reused for these diagnostic probes. The full 128 completions include the pilot entry, no-source trials and two exposure probes. They are not 128 online creators. No-source outputs often supplied unsupported details. None counted as verified deliveries.

In a separate replay, the sixteen revised choices were mapped back to their original catalogue summaries. Eight distinct summaries registered. The remaining eight could not reserve the same pitch again. This tests repeat handling on known records. It does not establish semantic understanding of every story, the production of sixteen successful replacements or a boost in artistic quality. Two anonymous draft readers favored other conditions in a six-way writing exercise.

### Boundaries

No platform-wide automatic trigger rates, remote synchronization, macOS or Linux reproductions, commercial editor round-trips or independent human response study were measured in this release. User-provided private records were not imported. The release contains no experiment choices, tool credentials or recordings from these trials. Use the [release notes](../docs/release-rc5.md) to reproduce the packaging check.
