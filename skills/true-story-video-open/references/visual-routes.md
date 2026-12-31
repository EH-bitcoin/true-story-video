# Direct a passage before picking its tools

## Another way in

Start from a particular detail the material can support. Before browsing tools, picture the scene as if it could be made. Where would attention settle? What would a viewer still be wondering on the next cut? Take that freedom back to the resources actually authorized.

If the obvious solution keeps winning by familiarity, briefly let a neglected part of **this** material set the terms. Change the viewer’s relationship to the event. A different palette on the same idea may leave the problem untouched. For a surprise when working locally, try `python scripts/try_angle.py` (中文加 `--language zh`). It offers a question, never a subject or a decision. Ignore it freely. With no tools, follow your own curiosity. The first idea may still be best. When torn, strip away the pitches. Imagine both with the same sound and comparable finish. Can the rival’s apparent flaw be fixed by one cut? Apply the same doubt to the favorite. Try the viable difference in pictures before spending the budget on polish.

**Try it on a drawing.** A line of ink seems to disappear at a fold. A moving close-up can show every fiber but lose which side was which. Holding both edges still as the fold opens lets the viewer try to join the line. If the record contains only the folded sheet, keep the gap. An invented continuation would settle the very question the source leaves open.

## When every alternative is the same shot

If a stronger option is worth exploring, set aside the favorite shot for one rehearsal. Stage the whole passage from another starting point before evaluating either. The optional `python scripts/try_angle.py --alternate` supplies a prompt for this, including in Chinese with `--language zh`. Repeat a draw with its `--seed`. Do not treat the prompt as a source, a shot to include, or a veto. If a problem needs only a small adjustment, skip the exercise.

## When a scene feels wrong

| What the rough cut does | A move worth trying |
|---|---|
| Every object is correct, yet the scene is interchangeable | Borrow a physical property of this particular material. Let it govern framing, sound, rhythm or the cut. Look for a consequence rather than the next named object. |
| The outcome seems settled while someone is still deciding | Pause before the answer. What possibilities are still credible? Move the first irreversible cue if it forecloses a choice by accident. A deliberate early reveal can open a better question. |
| A beautiful effect keeps returning | Watch its first and last use together. If the meaning or expectation has changed, the return may be the best shot. Otherwise try a different distance, source or stillness. |
| The existing renderer keeps deciding what belongs in the story | Keep what it does well. Restage just this passage, switch medium within permissions or use a truthful omission. Sunk cost earns no extra screen time. |

Preserve the intended visual identity across a change of medium through something concrete such as a shared contour, source of light or rhythm. Use the method below that can carry this particular passage. A measured explanation and an unresolved choice can live in the same film.

| Input and method | First useful test | Cost and failure | What remains editable |
|---|---|---|---|
| Licensed records, scans, photographs | Use the original frame and one crop. Match a fixed edge. Leave a beat to find the detail before marking it. Try the packaged [logbook](../assets/logbook/CREDITS.md). | Low render cost. Losing context, a false mark or an unreadable source can invalidate a crop. | Original + crop, timing and overlay. Keep lettering separate. |
| Original illustration, cut paper, layered drawings | Pose two silhouettes against a held background. Move articulated pieces with joints and occlusion. Test the contour at phone size. | Medium preparation. Reject rubber motion and decorative depth that changes evidence. | Independent transparent layers, transforms, redraws of the poses. |
| Local procedural 2D or 3D | Use explicit coordinates for scale, contact and timing. Match camera, shadows and gravity. Test a low-resolution action loop in an available renderer. | Geometry and light cost time, GPU support varies. A moving still cannot prove physical contact. | Scene source, seeds, units and animation curves. Re-render a changed shot. |
| A full 3D scene in an approved DCC such as Blender | Block action with simple forms before sculpting. Follow hand, object, surface and reaction through one cut. Check the first frame of contact at speed. | High render cost. Stop when anatomy or continuity fails. Try a closer point of view or a different medium. | Source project plus linked assets and render settings. A movie in the editor can be trimmed, not re-rigged. |
| Authorized footage or generated clips | Preview one short shot. Check moving edges, identity, hands, lighting, repeated details and style against both neighbors. If it could pass for a record, [identify the reconstruction](evidence.md#work-through-contradictions). | Variable cost and rights. Set a retry ceiling. Change the shot design if visual errors persist. | Trims, crop, compositing and replaceable plates. Document what needs a reshoot or regeneration. |

## From performance to action

1. Work at the target frame rate. Use the selected dry recording or real event sound to mark the last setup syllable, contact, first visible response, first answer in text, next word and next cut. Keep original source time distinct. A dramatic sound can lead a cut, but it cannot silently turn separate historical events into one.
2. Make a cheap real shot spanning the lead-in, contact and recovery. Keep the subject visible early enough to find it. If reaction starts on a camera cut, compare a cut that arrives a little earlier. Check the first consequential movement, its cause, and where attention goes. Try the action unmarked before adding labels.
3. If one line repeats the action, compare with the voice and matching subtitle removed in a copy. Keep effects intact. Preserve an accessible description when the words carry information the image cannot convey on its own. Judge both at phone size, first without a legend or production notes.
4. Rebuild just the weak element. A contact error calls for posing, an unreadable difference calls for viewpoint, and an empty scene may need a real actor, a trace of activity or an intentional change of perspective. If the chosen tool cannot do it, keep the best take and switch method within permission.

## Starting points


- [Build one shot and review two edits](shot-tests.md). Try a real move, an audio offset, then a private first-look HTML with or without an alternate. Use only observed marks.
- For an offline photograph exercise run `python scripts/render_logbook.py --help`. Inspect the editable shot description and rendered comparison. For measured signals use `python scripts/render_demo.py --help`. These examples have their own subjects and licenses.
- For a custom scene, keep each shot's frames and guide audio separate. Export at the project rate, inspect the reopened render at the same marked instants, and keep the source or a replacement guide with the [edit pack](edit-pack.md). For [Pro](motionharness.md), bind user-facing text, key evidence framing and audio controls to the actual composition.
