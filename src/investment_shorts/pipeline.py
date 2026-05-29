"""パイプライン全体のオーケストレーション。

データ取得 -> 台本生成 -> 音声合成 -> 動画合成 -> 出力
各段の結果をログしつつ、可能な限りフォールバックして最後まで完走する。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .config import Config, load_config
from .data import market, news
from .output import prepare_output_dir, write_artifacts
from .script.generator import generate_script
from .script.model import VideoScript
from .tts import synthesize
from .video.composer import compose_video

log = logging.getLogger(__name__)


@dataclass
class PipelineResult:
    out_dir: Path
    video_path: Path
    script: VideoScript
    tts_engine: str
    metadata: dict


def run(
    config_path: str | Path | None = None,
    today: date | None = None,
    skip_video: bool = False,
) -> PipelineResult:
    """1本分のショート動画を生成し、レビューフォルダに出力する。"""
    cfg: Config = load_config(config_path)
    today = today or date.today()
    log.info("=== 投資ショート生成開始 (%s) ===", today.isoformat())

    # 1. データ取得
    quotes = market.fetch_quotes(cfg.market.get("symbols", []))
    log.info("相場データ: %d 銘柄", len(quotes))
    headlines = []
    if cfg.news.get("enabled", True):
        headlines = news.fetch_headlines(
            cfg.news.get("feeds", []), cfg.news.get("max_headlines", 5)
        )
    log.info("ニュース見出し: %d 件", len(headlines))

    # 2. 台本生成
    script = generate_script(cfg, quotes, headlines, today)
    log.info("台本生成: 「%s」(%d文字)", script.title, len(script.narration))

    # 出力フォルダ準備
    out_dir = prepare_output_dir(cfg.output_dir, today)

    # 3. 音声合成
    audio_path = out_dir / "narration.mp3"
    tts_result = synthesize(script.full_narration(), audio_path, cfg)
    log.info("音声合成: engine=%s, %.1f秒", tts_result.engine, tts_result.duration)

    # 4. 動画合成
    video_path = out_dir / "video.mp4"
    if skip_video:
        log.info("skip_video=True のため動画合成をスキップ")
    else:
        compose_video(cfg, script, audio_path, tts_result.duration, video_path)
        log.info("動画合成: %s", video_path)

    # 5. 出力（台本・メタデータ・貼り付け用）
    metadata = write_artifacts(out_dir, script, video_path, tts_result.engine, today)
    log.info("=== 完了: %s ===", out_dir)

    return PipelineResult(
        out_dir=out_dir,
        video_path=video_path,
        script=script,
        tts_engine=tts_result.engine,
        metadata=metadata,
    )
