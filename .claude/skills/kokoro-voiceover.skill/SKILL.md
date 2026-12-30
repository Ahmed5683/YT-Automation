---

## CRITICAL MEMORY RULE (Render Free 512MB)
Always run `tts.py` as a separate subprocess: `python3 -I scripts/tts.py <dir> lines.json <out> af_heart`.
The process must exit completely (sys.exit(0)) so the ~330MB ONNX model is freed before rendering.

---
name: kokoro-voiceover
description: "Make natural English voiceover audio with the offline Kokoro voice af_heart. Use when someone asks for a video with narration, a voiceover or narration, including for stickman videos."
---

# Kokoro voiceover

## Voice
Always use `af_heart` (American woman) for every video and voiceover. Do not switch to another voice or ask which voice to use. Change it only if the person explicitly asks for a different voice in that request.

## CRITICAL MEMORY RULE (Render Free 512MB)
Always invoke `scripts/tts.py` as a separate subprocess, never import it in the same process as rendering:

```bash
python3 -I .claude/skills/kokoro-voiceover.skill/scripts/tts.py <download_dir> lines.json <out_dir> af_heart