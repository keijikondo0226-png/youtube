"""edge-tts による音声合成（無料・日本語・高品質）。"""
from __future__ import annotations

import asyncio
from pathlib import Path

from .base import TTSResult
from .util import audio_duration


def synth_edge(text: str, out_path: Path, cfg) -> TTSResult:
    import edge_tts  # 無ければ ImportError -> 上位でフォールバック

    voice = cfg.tts.get("edge_voice", "ja-JP-NanamiNeural")
    rate = cfg.tts.get("rate", "+0%")

    async def _run() -> None:
        communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
        await communicate.save(str(out_path))

    asyncio.run(_run())

    if not out_path.exists() or out_path.stat().st_size == 0:
        raise RuntimeError("edge-tts が音声を生成しませんでした。")

    return TTSResult(audio_path=out_path, duration=audio_duration(out_path), engine="edge")
