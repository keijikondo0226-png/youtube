"""無音音声の生成（最終フォールバック）。

TTS が一切使えない環境でも、文字数から尺を見積もった無音トラックを作り、
動画パイプライン自体は最後まで通せるようにする。
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .base import TTSResult, estimate_duration


def synth_silent(text: str, out_path: Path, cfg) -> TTSResult:
    duration = estimate_duration(text)
    # ffmpeg で無音 mp3 を生成
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=44100:cl=mono",
        "-t",
        f"{duration:.2f}",
        "-q:a",
        "9",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return TTSResult(audio_path=out_path, duration=duration, engine="silent")
