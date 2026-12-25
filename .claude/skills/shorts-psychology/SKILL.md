---
name: shorts-psychology
description: Designs and checks YouTube Shorts built on the "challenge trigger" - viewers stay to find out whether they are as sharp as they think. Use before choosing a topic or format, while writing a hook or script, and when reviewing a rendered Short or its retention numbers.
---

# Shorts psychology

The channel's niche is a feeling, not a topic: **"let's see if I can do this."** Topics change every episode; that trigger does not.

Read `lessons.md` for the principles and evidence, `formats.md` for the ladder, formats and a full example script. `questions.csv` holds 421 questions with real success rates.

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

1. **Instant self-check first.** The viewer must know within about two seconds, from the video alone, whether they got it. If not, drop the idea.
2. Use the ladder in `formats.md`: three levels, each harder and more surprising, the next question starting in the same breath as the last answer.
3. For each level fill in: "Most people are sure it's ___. It's ___." No confident wrong answer means it's only trivia. (Not needed for "How many have you done?")
4. Take questions from `questions.csv` or a source of similar quality, and check every answer against a second source.
5. Write for the user's own voice: short lines, one breath each. **Never use an AI voice.** Hand over the script with times, and take the recording through `shorts/tools/record.py`.

## Gate

Answer yes or no, quoting the line or frame that proves it. Fix every "no" before rendering.

1. Muted, by 1.0 s: is a question on screen that a stranger wants to answer?
2. Can they check themselves within two seconds of each answer?
3. Could a third to a half of viewers get level one?
4. Does every answer run straight into the next question, with no pause for "well done"?
5. Is level three the strangest and best-looking, not just the hardest?
6. Can someone who missed a level still win the next?
7. Is every number real, with its source on screen? No invented percentages.
8. Is each answer beyond argument?
9. Does the last line ask for their level and loop into the first?
10. Are the topic, titles and opening different from the last video?

## After publishing

Use `lessons.md` section 7 to turn YouTube Studio numbers into one change. Real numbers beat everything here: when they disagree, edit the lesson and name the video that showed it.
