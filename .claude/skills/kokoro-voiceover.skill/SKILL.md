---
name: kokoro-voiceover
description: "Make natural English voiceover audio with the offline Kokoro voice af_heart. Use when someone asks for a video with narration, a voiceover or narration, including for stickman videos."
---

# Kokoro voiceover

## Voice
Always use `af_heart` (American woman) for every video and voiceover. Do not switch to another voice or ask which voice to use. Change it only if the person explicitly asks for a different voice in that request.

## Steps
1. Get the files into a new empty folder (about 350 MB, needed again in a new chat). From https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/ download `kokoro-v1.0.onnx` and `voices-v1.0.bin`. Download `config.json` by cloning https://github.com/thewh1teagle/kokoro-onnx (it is in `src/kokoro_onnx/`).
2. Needs Python with `numpy` and `onnxruntime`. If a download or package is refused, say so and stop.
3. Write `lines.json`: a list of strings, one per line of narration, each in espeak-style IPA with stress marks and punctuation, under 500 characters. Write the IPA yourself from the script, using American pronunciation. Example for "Start tiny.": "stˈɑːɹt tˈaɪni."
4. Run `python3 -I <skill folder>/scripts/tts.py <download folder> lines.json <output folder> af_heart`.
5. Tell the person you cannot listen to the audio, so they should check pronunciation.