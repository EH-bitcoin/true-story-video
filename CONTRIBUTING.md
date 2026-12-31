# Contributing to True Story Video Open

Propose one concrete change with a small, shareable example. Describe what an editor sees, hears or can no longer modify. Remove private names, account details and recordings. For story pitches, supply an original item, an exact page or time and the image or data the filmmaker may actually show.

## Test locally

Use Python 3.8+ with FFmpeg on PATH or a compatible imageio-ffmpeg package. From this checkout run the following commands.

```sh
python -B -m unittest discover -s tests -v
python tools/package_open.py dist/true-story-video-open-2.0.0-rc.6.1.zip
python tools/package_preview.py dist/true-story-video-open-rc6-2.0.0-rc.6.1.zip
```

Choose a fresh ZIP name if one exists. The build accepts a fixed runtime list, LF text and three credited binary assets with pinned hashes. Add a new runtime resource to `tools/package_open.py` and link it from the relevant guide. Never add private takes, generated exports or service credentials. The test suite checks a freshly extracted artifact from outside its directory, rebuilds a modified watch copy and runs the old editions' compatibility cases too.

For additional tests on Python 3.10–3.12, install the packages in [requirements-test.txt](requirements-test.txt) in an isolated environment and supply Chromium through `TEST_CHROME` or Playwright. Review skips. The installed skill itself needs none of the test libraries if FFmpeg is available.

## Choose an extension point

- **Language** — Add a short language-specific guide, including actual spoken copy, a near miss, date or unit handling and pronunciation risks. Route to it from [SKILL.md](skills/true-story-video-open/SKILL.md). Invite native review and add an evaluation case.
- **Provider** — Convert a sanitized response to [alignment/1](skills/true-story-video-open/schemas/alignment.schema.json). Add a word or phrase fixture, a missing-word test and one reported normalization. Keep credentials and network requests out of the offline core. The recording-only path must still work.
- **Editor** — Document the receiving version, media paths and which controls survive. Test one visible edit and one audio change from a clean import. State the losses. An OTIO parse alone does not prove native editor support.
- **Evidence** — Include source and locator, claim scope, timebase, rights note and a counterexample. Test a broken reference. A checker validates structure, humans validate reasoning.
- **Changes to a file format** — Keep readers for known unversioned inputs where promised. Version incompatible shapes separately, add examples and update schemas, tests and [changes](CHANGELOG.md). Declare any commands that cost money, transfer data or overwrite content.

## Optional typography build

The demo requires no installed fonts. To redesign its English lettering, use Pillow with the repository's Instrument Serif and the [IBM Plex Mono Medium font](https://github.com/google/fonts/blob/main/ofl/ibmplexmono/IBMPlexMono-Medium.ttf). The tested mono font SHA-256 is `a9b4c49bb299e05b5f6c481e7fb5e78943d2793249a0c8874ab574a2d1ea6755`. Run `python tools/make_type.py path/to/IBMPlexMono-Medium.ttf new-lettering.json`. Inspect every title at phone scale before updating the template. Keep both OFL notices.

## Additional studies

- To rebuild logbook type panels see [artwork instructions](skills/true-story-video-open/assets/logbook/CREDITS.md) and [the development helper](tools/make_logbook_assets.py). A deliberate media change requires reviewing the credit and updating the corresponding digest in `tools/package_open.py`.
- The [radio experiment](examples/radio/README.md) is separate. Keep its renderer, private auditions and large texture maps out of the portable archive.
- Use a fresh [blind writing trial](evals/blind/README.md) to evaluate reader impact. Keep localization and humor tied to the record. An automated pass cannot certify taste.

## Review

Use [evaluation cases](evals/README.md) in a fresh context, record limitations and never use agent feedback as measured audience preference. See [security](SECURITY.md) for private reports. Leave the original and RC.1 directories unchanged for historical comparisons.
