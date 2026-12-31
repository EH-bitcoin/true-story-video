# Exchange a cut across editors

Choose what the recipient can import. State which layers remain editable and which have been rendered. Keep media and fonts under the project directory where redistribution is allowed. Ship track gains, color and caption settings that affect a rebuild.

## Start with an editor-neutral handoff

Place the silent clean plate, the full mix or its separate aligned stems, and a caption file at frame zero. Never stack the approved mix on top of its constituents. Preserve picture fps, canvas and final duration. Use the shot table to recreate cuts and identify where original artwork, titles or evidence crops can be replaced. For a receiving application with unknown interchange support, test this route first.

## Optional OpenTimelineIO JSON

With a complete [edit manifest](edit-pack.md) referencing [evidence](evidence.md), generate a new file beside the manifest before building the ZIP. Add its basename to `extras`.

```sh
python scripts/export_otio.py source/edit-pack.json source/cut.otio
```

The [exporter](../scripts/export_otio.py) splits a rendered plate at evidence boundaries, carries claim IDs in clip metadata, fills unindexed spans from the same plate and adds each aligned stem once. URLs are relative to the OTIO file. Keep the folder intact. SRTs remain sidecars. No proprietary animation curves, text controls, transitions, grade, mix automation or font settings transfer through this exporter. If you need them, provide the editable sources too.

OTIO is optional JSON output. To test with the [OpenTimelineIO reader](https://opentimelineio.readthedocs.io/en/latest/tutorials/otio-file-format-specification.html), load it from an unpacked copy. Compare track types, cut boundaries, linked file locations and final duration. Then import into the requested editor, adjust one cut, solo a track and render a short region if possible. Report reader and editor checks separately. Editors and versions differ in accepted formats.

## Native requests

- **MotionHarness Pro** — Follow the [native Pro guide](motionharness.md). Deliver a separate tested `.vmg` when requested. A ZIP, OTIO, Standard file or renamed video cannot stand in for a Pro project.
- **Code-based timeline** — Preserve the actual composition, dependency lock, editable props, fonts, relative assets and the renderer command for that repository. For Remotion, verify the locally installed version and composition ID. Check a clean render with one changed title and one changed timing value.
- **Other editors** — Use the recipient's stated format and test the specific importer when available. If native conversion is unavailable, identify that gap explicitly. Provide the verified portable layers within scope. Never advertise untested native support.
