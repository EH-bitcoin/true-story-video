# Connect the cut to the record

Start with a checkable detail small enough to show. For a time claim, ask whose clock, which unit, what precision and how the origin was defined. For a first or only claim, search for earlier counterexamples and define the population. For a cause, ask whether a record shows a mechanism, a correlation, a sequence or a witness's interpretation. Preserve material uncertainty in the spoken line and its translation.

## Work through contradictions

- Inspect the primary record at the cited page, row, figure or time. Prefer an independent source for a contested reading. Record who says what and whether one account merely repeats another.
- If records disagree, check time zone, version, calendar, rounding, measurement method and translation. Attribute unresolved versions. Drop the disputed precision if the film can stand without it. Do not combine incompatible numbers into an invented midpoint.
- Distinguish a witness's words from independent verification. For identifiable people, minimize unnecessary personal detail. Avoid attributing blame or a motive from an image. Keep a sensitive oral history local unless sharing is approved.
- An unmistakable drawing or diagram needs no generic badge. Whenever a reenactment, simulation or invented detail risks passing as recorded evidence, state what is reconstructed or uncertain in the audience’s language at first risk. Use a readable in-scene cue or a brief introduction. Keep a visible disclosure through any passage that would otherwise mislead on mute or in a standalone excerpt. Preserve required notices. A stock illustration may explain geometry. Only an actual observation can establish what was visible on that occasion. Retain credit and usage notes for each item. If no rights to ship the original, supply a lawful substitute and a retrieval reference.
- If the network is unavailable, work from supplied records. Call out what you could not open. A link alone is not an inspected record.

## One evidence map per cut

Use [evidence/1](../schemas/evidence.schema.json) for a traceable film. Keep the file beside the edit manifest. It can represent selected key shots, or one ordered sequence covering the film. Times use the actual cut's fps, zero-based frames and exclusive ends. Link each shot to claims and claims to sources. Repeat a claim ID when a shot returns to the same point. Distinguish `observed`, `reported`, `inference` and `hypothesis`. Record a source's title, stable URI or local identifier, precise locator, credit and rights notes. Optional `asset` points to an included file from the edit root. Index it separately in the manifest.

```sh
python scripts/check_evidence.py assets/apollo/evidence.json --frame 324
```

In [this worked case](../assets/apollo/evidence.json), the broadcast establishes the order of spoken calls. The NASA table gives the interval from range zero to umbilical disconnect. Measuring the announcer's pause would answer a different question. See [source limits](../assets/apollo/CREDITS.md).

For a `reconstruction` shot, keep the nonempty `label` in the evidence map. It documents the distinction for editors and does not automatically become screen text. The checker validates IDs, ordered ranges, declared labels and matching picture clocks. It never fetches a URI or decides whether a record supports a claim. Check the actual frame and its spoken, captioned and translated claims manually. For a correction, follow the affected claim IDs back to every shot. Recheck audio, captions, covers and post copy, update all affected ranges and ship a fresh matching pair.
