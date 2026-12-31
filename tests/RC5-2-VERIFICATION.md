# 2.0.0-rc.5.2 · Verification and limits

This preview gives separate starting points for a new story, a commissioned rewrite and a local edit in Chinese. It leaves the choice of voice, opening and ending to the writer. It has no detector, scoring model, style blacklist, minimum number of drafts or new dependency. The [reading protocol](../evals/narrative.zh-CN.md) and its optional utility are for evaluation only.

## Reproduction

The baseline is tag v2.0.0-rc.5.1 at 0b557a6. Its source, distributables and installed copy matched the baseline snapshot after testing. The local copy of RC.5.2 uses a new directory. The installer refused an existing destination. Only the chosen preview alias is installed. The canonical name is available separately for empty directories.

| Artifact | Files | Local Markdown targets checked, including repeated links | SHA-256 |
|---|---:|---:|---|
| Canonical | 90 | 174 | `8f8e1a124cb489195ad2626f19cacf803ff744d30efa9f7da8429810c061262e` |
| Opt-in preview | 90 | 171 | `cd3d3f0ea3a355b0e650a68c4408ba6d591fd2a40cacdbccd801d346de0b3dbd` |

Each package rebuilt byte for byte on this machine. They differ in SKILL.md, two getting-started pages and agents/openai.yaml. Both passed the skill validator and isolated doctor checks for text and topic checks. The preview installation matches its ZIP. The canonical archive matches the source skill. Compared with RC.5.1 the eight changed files are the entrance, two getting-started pages, three writing and directing guides, the preview identifier in doctor.py and the version constant in runtime.py. No production script logic, schema, asset or preference data changed. The audio handoff text is unchanged with one subheading nested under the new heading. The Chinese text path is 1,223 characters up to the handoff heading, compared with 1,865 in the earlier writing section. This counts source characters including Markdown. It does not measure tokens loaded by a client.

## Local automated checks

On Windows with Python 3.10.11, FFmpeg 9.0.2, jsonschema 4.26.0, OpenTimelineIO 0.18.1 and Playwright 1.59.0, 114 unit and integration tests passed, plus three native comparison tests. No skips. Test modules ran in separate processes. An initial repository link check caught a missing report in the README while work was underway. The check and the full suite passed with the report in place.

```sh
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 evals/test_native_compare.py
```

The suite covers an offline render and package reopen, a subtitle change, reconstruction from a separate archive, an OTIO read, opt-in history, duplicate and reservation behavior, media timing, interactive listening utilities, corruption and the reader assignment tool. The rendered fixtures are engineering checks. They do not establish narrative quality. There was no live voice test, new production film, third-party editor import, real platform trial or cross-OS test for this revision.

## What was actually compared

A small diagnostic compared the previous release, a pruning-only variant and a draft with local revision advice on four common tasks. The submitted text and the coordinator's identity keys stay outside this repository. In the first full comparison, both candidate rewrites kept an unwanted break in a previously criticized passage. Anonymous readers agreed on the old version in eight pairs and on the candidate in six. The initial candidate was retired. The final change distinguishes full retelling from polishing and asks what the listener learns from a pause or from following a search.

Each round used two repeats per version with 16 tasks in each repeat. Thirty pairs per round shared inputs, with four further open discovery trials per round. The two held-out source packets were replaced between rounds. The later packets were prepared by a separate researcher after the final package was fixed. Eight writer sessions ran two batches each across rounds. The batch split changed to keep opposite styles apart and put each repeated writing task in a context that had not written that task. Earlier context still existed, including other stories or a related style. The same model family was used throughout. These are clustered repeats, not 128 independent writers. An additional fresh context used the final version for 18 transfer, scope, preservation and handoff checks.

## Results on the final frozen package

| Outcome | Count of pairs |
|---|---:|
| Both readers chose RC.5.2 | 6 |
| Both chose RC.5.1 | 8 |
| Opposite choices | 5 |
| One accepted either, one chose RC.5.2 | 4 |
| Both accepted either | 1 |
| Same text, shown once | 6 |

The readers chose RC.5.1 / RC.5.2 / either in 11 / 8 / 5 and 10 / 13 / 1 pairs respectively. No reader selected neither or uncertain. The identical pairs were short, explicitly protected texts. The same readers saw the two rounds, with changed order, and could recognize the development cases.

On one known rewrite both new drafts dropped the unhelpful split, and both moved toward a similar start. In one pair readers preferred the new telling. In the other they differed about returning to background before answering the central question. A familiar story with a different assignment kept its useful short reveal. Two independent repeats of the family-album prompt received a common preference for the new writing. The same did not hold for every tone.

In the four pairs from the two new records, the readers agreed on the candidate once, on the baseline twice and disagreed once. One source yielded opposite results in the two repeats. The candidate handled a change in price well in one telling and made a change of speaker harder to track in another. A separate panel read ten pairs without line breaks. It preferred the earlier writing in three, the new in two and gave mixed or equal choices in five. No counts were pooled.

The independent record checker flagged an unsupported inference in an additional draft. Another associated a person's prior knowledge with an institution's disclosure policy. These overstatements should be narrowed to what the record actually says. They remain in the raw private trial record. The same fresh context also repeated a clumsy explanatory interruption observed during the pilot. The evidence does not support switching the default or a claim of general improvement.

At the file level, creation order matched the planned assignments. Some authors made further edits before turning in the batch. We use the first delivered batch, not undisclosed intermediate drafts. Two short protection cases used excerpts rather than full passages. The testing sessions were not isolated at the individual task level. No independent human judgment was received at the time of packaging.

## What this can establish

The two readers are agents. Human reactions must be recorded separately. Comparing two reading orders and a separate copy with line breaks removed does not isolate a causal effect of layout. The good-text tests are short excerpts with explicit protection. They do not establish that an unsignalled polished paragraph will always survive. Free choices are checked for overlap and evidence, with no implied catalogue outside the permitted task. No reader vote overrides a source error. This is a side-by-side preview. Keep the old edition available.
