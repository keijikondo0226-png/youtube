"""TTS 補助ユーティリティ。"""
from __future__ import annotations

import subprocess
from pathlib import Path


def audio_duration(path: Path) -> float:
    """ffprobe で音声長(秒)を取得する。失敗時は 0.0。"""
    try:
        out = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return float(out.stdout.strip())
    except Exception:
        return 0.0
