# Contributing

A useful story pitch contains an original record, a detail a viewer can inspect, and a feasible way to show it. In an issue, name the collection, exact figure or entry, who made the record, and the specific image or recording an editor could use. If access or reuse rights are unclear, say what still needs verification. [Story pitch form](https://github.com/EH-bitcoin/true-story-video/issues/new?template=story.yml)

For a checker bug, include the command, Python and FFmpeg versions, expected behavior and the smallest media sample you can share. Remove private material from your sample and logs. The program returns 0 for passed technical checks, 1 for failed checks and 2 for an unavailable input or dependency.

Run the public-package tests with Python and FFmpeg available.

```sh
python -m unittest discover -s tests -v
```

Build the same standalone skill ZIP as the release from the repository root.

```sh
python tools/package_skill.py dist/true-story-video.zip
```

The packager includes the runtime files on its manifest and the project license. If you add a runtime reference, add its path to the manifest. The tests open the ZIP and check the links from there.
