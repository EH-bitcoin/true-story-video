# Direct a voice without choosing the user's provider

Start with the best authorized take the editor has. Decide which parts of the picture or transcript must remain fixed. If a requested voice is unavailable, keep the named voice on the brief, complete the text, pronunciation and timing work, and identify exactly what is missing. Do not silently substitute a different speaker.

## Choose the route

| Material | Action | Handoff |
|---|---|---|
| Finished master with a bad sentence | Compare the original take, voice stem and final mix at the same words. A masked consonant may need a quieter effect. | Identify the first version that contains the problem. Never promise isolated sources from a flat mix. |
| Human recording | Keep the original take unchanged. Mark actual phrase starts, ends and breaths by ear. Check speaker permission before redistribution. | Give the editor take ID, transcript, usable ranges, mic or room differences and the aligned stem. |
| Local synthesizer | Use the established local engine and language if available. Inspect supported output formats. Preserve its actual input text separately. | Save PCM or the native master and the chosen voice/model identifier. Mark manual or estimated boundaries. |
| Hosted TTS | Use only an authorized service, permitted text and agreed budget. Check available voices and model features on the account. Try one representative line before a long generation. | Record the chosen settings and nonsecret IDs. Keep raw authorization headers, private links and unused account responses out of the handoff. |
| Silent film or unavailable audio tools | Follow an explicit silence request. If speech was requested but cannot yet be made, supply the script and provisional timing that remain useful. | Identify the outstanding audio work. Never pass an unintended silent export as the requested voiced film. |

### When the voice is open

Follow a named choice or an approved series voice. When the user wants help choosing, offer two readings of a difficult passage in their language. One might invite a friend closer to a detail. Another could weigh two readings of a record before giving an answer. Specify the action, ease of understanding, limits and cost. Use available samples first. For an open creative brief choose the best suitable, authorized option and record why. A local or human take can win. An explicit request to choose personally takes precedence. Keep a pending voice choice open if it blocks only recording.

Read [optional hosted voice choice](hosted-voice.md) only for provider advice or signup. Never place promotions in a script, film, handoff, technical result, or unrelated conversation. No registration is required by this skill.

### What to listen for

Write a playable direction. For example a guide recognizes a familiar detail, checks a date and quietly revises their first impression. Choose a test passage spanning the change, a proper noun, a number, a qualification and the following breath. Preserve a plain reading for comparison. Vary one factor where practical. A generation tag belongs only in a supported engine's send text. If the voice reads the tag or overacts, remove it and audition the plain version. For [Yui](yui-profile.md), the example settings describe a specific historical take.

Listen to the selected **whole dry take before locking flexible picture**. Note the word and second of any false emphasis, premature reset or clipped consonant. Replay with adjoining sentences, then in the mix at low phone volume. A silent environment, a transcript, speech recognition or measured silence alone cannot confirm a natural delivery. Mark listening pending honestly. Compare two short recordings privately on the [offline blind player](../assets/listen.html). Its level matching is approximate. Pin the same thought separately in each clip. Record whether the words match. With a rewrite, judge the two treatments as a whole. The player records unique time played on each side, which proves neither attention nor a complete listen. Export the locked decision before shuffling.

### Repairs with a locked picture

1. Measure the exact window, frame rate and neighboring vocal edges. Preserve locked wording. Record the previous sentence, the target and the next sentence together when possible. Match room tone, distance, pace and energy.
2. Cut the replacement on its audio sample clock. Keep the lead-in breath once. Listen through both joins. If a word will not fit, seek a better performance or an approved rewrite before altering speed. Keep the other layers and timeline duration fixed.
3. When timing is flexible, let the listener identify an object or compare two frames before revealing the answer. Recheck the next caption, the action and the first spoken answer independently. Move an early subtitle before adding silence to a good take.
4. Follow [formats](formats.md) to import alignment, assemble a take and verify output. A precise timestamp describes this recording only. Never reuse it across a regeneration without checking.

## Add an engine without altering the editorial workflow

A minimal adapter supplies a local, decodable take plus the exact text or a transcript. Optional source alignment is in seconds and identifies its precision. Translate provider-specific keys at the boundary. Keep raw marks separately for diagnosis. Only claim measured timing when it actually came from the take.

- ElevenLabs-style original character arrays can be passed directly to the [normalizer](../scripts/normalize_alignment.py). Use the text sent on this request. Treat normalized speech or expanded numerals as a different representation until reconciled.
- For a word-offset service, convert offsets and durations using that engine's declared time unit. Supply `words` with `word`, `start` and `end`. For a human, local aligner or timestamped transcript, use `segments` at the available phrase precision.
- For audio without timing, run [voice review](../scripts/review_voice.py) on the take alone. Manually mark phrases or report final-only timing. Never fabricate character times by dividing duration by text length.
- For more than one speaker, keep one dry track and phrase table per speaker. Check overlapping dialogue in the final mix. The current single-voice audit accepts one ordered lane per invocation.
