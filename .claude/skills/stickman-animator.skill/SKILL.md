---

## CRITICAL MEMORY RULE (Render Free 512MB)
Run the scene script as its own subprocess: `python3 scene.py output.mp4 [wavs...]`.
Never import rig/scenery in the same process as kokoro-voiceover.

name: "stickman-animator"
description: "Make hand-drawn style stick figure videos with code, with original backgrounds and visuals designed fresh for every video, walking, faces, camera cuts, handwritten captions and sound effects. Use when someone wants an animated stickman video, or says one looks plain or static."
---

# Stickman animator

`scripts/rig.py` has the figure, hand-drawn lines, camera, captions, sound effects and MP4 writer. `scripts/scenery.py` has the backgrounds. `scripts/sample.py` is a 10-second vertical example. Read all three, copy `scripts/` and `assets/` to a working folder, and write a new scene script modeled on the sample. Needs Python with Pillow and numpy, plus ffmpeg.

## Always use the hand-drawn look
- Call `boil(t)` at the start of every frame.
- Never leave a plain background. A flat colour or simple gradient counts as plain.
- Sketch the opening background in over the first 1 to 1.5 seconds and draw it before the characters. Later backgrounds can draw in faster or arrive with a camera move.

## Design a new world for every video
- Do not reuse the backgrounds in `scenery.py` (park, rain, sunset, night, autumn, lake, garden, room) as they are. Treat them as examples of the drawing method and write new background code for each video. Do not copy scenes from an earlier video either.
- Before coding, choose a visual theme that belongs to the topic, with its own colour palette, lighting and texture. Examples of directions: blueprint, chalkboard, old map, paper cut-out, neon city, ink wash, museum, deep sea. Invent others and do not repeat the last one used in the chat.
- Make places authentic: include the objects that would really be there (a trading desk has screens, charts, a chair, a mug and cables). Look up reference facts when the place, period or science matters.
- Give each scene its own setting or a clearly different angle, with foreground, middle and far layers.
- Add background movement that fits the place, such as drifting dust, traffic, rain, flickering screens or swaying plants.
- Use a different visual idea to explain each point: a metaphor, a cutaway, a zoom into something, a map or a physical model. Avoid repeating the same chart, progress bar or text card.
- Keep the figure and captions easy to read against every background.
- List the theme and each scene's setting before writing code, and check that no two look alike.
- Draw new props with `line` and `circle` so they wobble too.

## Make it lively
- Change something every 1 to 2 seconds: an action, reaction, cut or zoom.
- Show the idea through what characters do, not through titles.
- Use close-ups for feelings and camera shake for impacts.
- Keep captions to a few words.
- Use original characters.

## Voiceover
If the kokoro-voiceover skill is available, use it and pass the WAV files to `render(..., voices=[(start_seconds, path)])`. Otherwise make the video without narration and say so.

## Before sending
Extract at least one frame from every scene with ffmpeg and look for overlaps, cut-off text, broken limbs, and backgrounds that look plain or alike. Say that stills cannot confirm the motion or sound.

The caption font is Patrick Hand (SIL Open Font License, see `assets/OFL.txt`).