---
name: shorts-psychology
description: Checks YouTube Shorts ideas, genres, scripts, hooks and finished edits against the psychology of attention and persuasion. Use before choosing a genre or topic, while writing or rewriting a Short's script or hook, and when reviewing a rendered Short or its retention numbers.
---

# Shorts psychology

Read `lessons.md` first. It holds the principles, how strong the evidence is for each, and the myths to avoid.

## Choosing a genre or topic

1. Score each candidate 0-3 on the ten tests in `genres.md`. Write the reason for each score before adding anything up.
2. Copy `scores.json`, replace the candidates, and run `python3 score.py your-file.json`.
3. If the leader wins under half the stress tests, call it a tie and say so. Break ties by making one Short of each and comparing "viewed vs swiped away".
4. Do not raise a score because the user likes the idea. Say where their favourite loses.

## Writing a script

1. Finish this sentence before writing: "Viewers believe ___, but actually ___." No answer means no video.
2. Write the first second as three things at once: **picture**, **on-screen words** (3-4 at most), **sound**. The danger or the contradiction must be visible with the sound off.
3. Pick a story shape from `lessons.md` section 3.
4. Mark where each question opens and closes. At least one must be open at every moment until the last line.
5. Run the gate below, then fact-check every claim. A hook the video does not pay off fails.

## Gate

Answer yes or no, quoting the line or frame that proves it. Fix every "no" in 1-5 before rendering.

1. Muted, on the first frame: can a stranger name the subject?
2. Muted, by 1.0 s: can they see that something is wrong, at risk or impossible?
3. Does the hook break something the viewer already believes?
4. Is the main question still open until the last fifth of the video?
5. Is every claim true and sourced, and does the ending deliver what the hook promised?
6. Is the viewer's own body or life in it within about 5 s?
7. Does the picture show the change happening, not just before and after?
8. Does each sound mark something visible?
9. Does a new question, reveal or view arrive at least every 4 s or so?
10. Does the last line run into the first one?
11. Could someone retell it in one sentence?

## After publishing

Use the table in `lessons.md` section 6 to turn YouTube Studio numbers into one change for the next Short. Real numbers beat everything in this skill: when they disagree, edit `lessons.md` and note the video that showed it.
