# An editable MotionHarness Pro handoff

Use the approved cut as the timing and framing reference. Run `mh doctor`, `mh skill --list` and `mh skill --reference pro` for the installed CLI. Check current command help before using the examples below. Create the working project with `mh new ./film-pro --type pro`, or continue the existing Pro project. Match the canvas, frame rate, cut points, duration and mix. [Official project and packaging guide](https://github.com/MotionHarness/motionharness/blob/main/README.zh-CN.md) · [Official authoring guide](https://github.com/MotionHarness/motionharness/blob/main/products/cli/skills/mh-author/SKILL.md)

## Build the controls the next editor needs

Keep scene graphics separate from captions, source credits and mandatory notices. If you [choose an overlay](direct.md#graphics-in-the-frame), let the editor hide it with its backing in one action. Test the result on an exported frame, including a join with reused footage.

- Give each caption a saved text field and an independently adjustable time window in Studio. For a title-led silent cut, expose the actual on-screen titles.
- Assemble the picture from the shot sources. Put the important evidence on a selectable instance and bind useful controls to its rendering, such as crop, scale or the position of an annotation. Reserve the full-length master for comparison. When reusing a flattened shot, identify its time range, baked elements and available edits in the handoff.
- Add each sound layer actually used as its own named, time-aligned audio instance. Mix the stems to match the approved gains and timing. Specify any combined layers surviving in an older recording.
- Keep media and fonts inside the project, with project-relative references and redistribution licenses or permissions. Include credits and font license files. Identify any licensed substitution and its effect on the approved cut.

For a narrated project, use the final timed voice stem at timeline zero. Keep dry takes for replacement outside the live mix. Check that the voice is heard only once, that solo and mute work independently and that the intended pauses survive export. Compare the first syllable, the decisive action and the next caption on the reopened render. When moving a block of time, include dependent sound and annotation layers. Keep the prior project intact.

## Test the file that will be delivered

Pack the current work with the official CLI. Preserve the project's lockfile. If dependency preparation fails, use the error and this project's package manager declarations to check the required Node and package manager versions. A green doctor result alone cannot verify the reopened project. Use fresh paths and keep the authoring directory and edit ZIP out of the reopened project's media search path.

```sh
mh pack ./film.vmg --project ./film-pro
mh unpack ./film.vmg ./reopened
mh inspect --view summary --project ./reopened
mh render ./baseline.mp4 --project ./reopened
mh unpack ./film.vmg ./edit-test
```

1. Confirm the reopened project type is Pro. Decode the baseline export and compare its timing, opening, evidence reveal, ending and audio with the approved master.
2. In the disposable `edit-test` copy, change a visible Pro control at a known time, such as a caption's text and in-point or an evidence crop. If the cut has sound, also mute one stem during a passage where you can hear it. Use Studio (`mh open ./edit-test --local-only`) or the saved-value commands documented by the installed Pro guide.
3. Run `mh render ./edited.mp4 --project ./edit-test`. Compare decoded pixels in the affected region and audio samples in the chosen passage against the baseline. Check that the intended edit is visible, the muted part drops out and the other layers still play. For a silent film, verify the visual change and continued silence.
4. Deliver the original tested `.vmg` as a separate link. Identify the controls, any baked elements and the edits you verified. If the available project is Standard or the Pro export cannot be verified, mark the requested Pro handoff as incomplete and deliver the usable files within the brief.
