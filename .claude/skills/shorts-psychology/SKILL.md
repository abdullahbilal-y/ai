---
name: shorts-psychology
description: Designs and checks YouTube Shorts built on the "challenge trigger" - viewers stay to find out whether they are as sharp as they think. Use before choosing a topic or format, while writing a hook or script, and when reviewing a rendered Short or its retention numbers.
---

# Shorts psychology

The channel's niche is a feeling, not a topic: **"let's see if I can do this."** Topics change every episode; that trigger does not.

Read `lessons.md` for the principles and evidence, `formats.md` for formats, hooks, episode ideas and a full example script.

## When the user gives an example

An example shows the feeling they want. It is not the brief.

1. Say in one line what makes the example work.
2. List at least eight ideas with the same mechanism on different topics. The example may be one of them, never the seed for the rest.
3. Look for evidence against the mechanism too, and report it.
4. If your answer closely matches their example, say why it beat the others or keep looking.

## Choosing a format or episode

1. Score candidates 0-3 on the ten tests in `formats.md`, writing the reason first.
2. Copy `formats.json`, replace the entries, run `python3 score.py your-file.json`.
3. If the leader wins under half the stress tests, call it a tie.
4. Do not use the same format, setting or opening line twice in a row.

## Writing a script

1. Fill in: "Viewers think they can ___. Most get it wrong because ___. Afterwards they can ___." If any blank is empty, there is no video.
2. Use the five beats: **test, commit, miss, tell, win** (`lessons.md` section 2).
3. The test must be visible, muted, in the first second.
4. Write for the user's own voice: short lines, one breath each, no tongue-twisters. **Never use an AI voice.** Hand over the script with a time per line, and take the recording through `shorts/tools/record.py`.

## Gate

Answer yes or no, quoting the line or frame that proves it. Fix every "no" in 1-7 before rendering.

1. Muted, by 1.0 s: can a stranger see there is something to solve?
2. Does it look like something they could do?
3. Do they have to commit to an answer before the reveal?
4. Is there a documented reason people get it wrong? Name the source.
5. Does missing it feel normal, never stupid?
6. Do they get a win before the end, using what they just learned?
7. Is every number, "expert" and "pro" claim true, and is the answer shown in the video?
8. Is the final answer held until the last fifth?
9. Is the answer undeniable on screen, with no room for "well, actually"?
10. Does the end run back into the start?

## After publishing

Use `lessons.md` section 7 to turn YouTube Studio numbers into one change. Real numbers beat everything here: when they disagree, edit the lesson and name the video that showed it.
