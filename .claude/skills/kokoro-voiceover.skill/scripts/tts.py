"""Kokoro voiceover TTS (low-memory, int8 auto-download, Render Free 512MB safe)."""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

import gc
import json
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np
import onnxruntime as ort

BASE_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
MODEL_FILE = "kokoro-v1.0.int8.onnx"
VOICES_FILE = "voices-v1.0.bin"
CONFIG_FILE = "config.json"


def ensure_files(download_dir: Path):
    download_dir.mkdir(parents=True, exist_ok=True)
    files = {
        download_dir / MODEL_FILE: f"{BASE_URL}/{MODEL_FILE}",
        download_dir / VOICES_FILE: f"{BASE_URL}/{VOICES_FILE}",
    }
    for path, url in files.items():
        if not path.exists():
            print(f"Downloading {path.name} ...", flush=True)
            urllib.request.urlretrieve(url, path)
            print(f"Downloaded {path.name}: {path.stat().st_size // 1_000_000} MB", flush=True)

    cfg = download_dir / CONFIG_FILE
    if not cfg.exists():
        try:
            urllib.request.urlretrieve(
                "https://raw.githubusercontent.com/thewh1teagle/kokoro-onnx/main/src/kokoro_onnx/config.json",
                cfg,
            )
            print("Downloaded config.json", flush=True)
        except Exception as e:
            print(f"config.json download failed ({e}); writing minimal config", flush=True)
            cfg.write_text(json.dumps({"vocab": {}, "sample_rate": 24000}))


def make_session(model_path: str):
    so = ort.SessionOptions()
    so.intra_op_num_threads = 1
    so.inter_op_num_threads = 1
    so.enable_cpu_mem_arena = False
    so.enable_mem_pattern = False
    so.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
    return ort.InferenceSession(
        model_path,
        sess_options=so,
        providers=["CPUExecutionProvider"],
    )


def main():
    if len(sys.argv) < 5:
        print("Usage: tts.py <download_folder> <lines.json> <output_folder> <voice>")
        sys.exit(1)

    download_dir = Path(sys.argv[1])
    lines_path = Path(sys.argv[2])
    out_dir = Path(sys.argv[3])
    voice = sys.argv[4]

    out_dir.mkdir(parents=True, exist_ok=True)
    ensure_files(download_dir)

    model_file = download_dir / MODEL_FILE
    voices_file = download_dir / VOICES_FILE
    config_file = download_dir / CONFIG_FILE

    from kokoro_onnx import Kokoro

    session = None
    try:
        session = make_session(str(model_file))
        kokoro = Kokoro.from_session(session, str(voices_file), str(config_file))
    except Exception:
        kokoro = Kokoro(str(model_file), str(voices_file), str(config_file))

    lines = json.loads(lines_path.read_text(encoding="utf-8"))
    if isinstance(lines, str):
        lines = [lines]

    for i, text in enumerate(lines):
        samples, sr = kokoro.create(text, voice=voice, speed=1.0, is_phonemes=False)
        samples = np.asarray(samples, dtype=np.float32)

        wav_path = out_dir / f"line_{i:02d}.wav"
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            pcm16 = np.clip(samples * 32767.0, -32768, 32767).astype(np.int16)
            w.writeframes(pcm16.tobytes())

        print(f"wrote {wav_path} ({len(samples)/sr:.2f}s)", flush=True)
        del samples, pcm16

    try:
        del kokoro
    except Exception:
        pass
    if session is not None:
        del session
    gc.collect()


if __name__ == "__main__":
    main()
    gc.collect()
    sys.exit(0)