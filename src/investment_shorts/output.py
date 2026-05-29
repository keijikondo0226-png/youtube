"""レビュー/手動アップロード用のフォルダ出力。

output/<日付>/ に以下を書き出す:
  - video.mp4       … 完成動画
  - script.txt      … 読み上げ台本（誤読チェック用）
  - metadata.json   … タイトル/説明/ハッシュタグ（コピペ用）
  - upload.md       … YouTube/TikTok へ貼り付けやすい整形テキスト
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .script.model import VideoScript


def prepare_output_dir(base: Path, today: date) -> Path:
    out = Path(base) / today.strftime("%Y-%m-%d")
    out.mkdir(parents=True, exist_ok=True)
    return out


def write_artifacts(
    out_dir: Path,
    script: VideoScript,
    video_path: Path,
    tts_engine: str,
    today: date,
) -> dict:
    """台本・メタデータ・貼り付け用テキストを書き出し、要約dictを返す。"""
    out_dir = Path(out_dir)

    # 読み上げ台本
    (out_dir / "script.txt").write_text(
        f"# {script.title}\n\n{script.full_narration()}\n", encoding="utf-8"
    )

    # メタデータ
    metadata = {
        "date": today.isoformat(),
        "title": script.title,
        "description": script.description,
        "hashtags": script.hashtags,
        "disclaimer": script.disclaimer,
        "tts_engine": tts_engine,
        "video": video_path.name,
    }
    (out_dir / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 貼り付け用 markdown
    tags = " ".join(script.hashtags)
    upload_md = (
        f"# アップロード用メモ（{today.isoformat()}）\n\n"
        f"## タイトル\n{script.title}\n\n"
        f"## 説明文\n{script.description}\n\n"
        f"## ハッシュタグ\n{tags}\n\n"
        f"---\n"
        f"動画: {video_path.name}\n"
        f"TTS: {tts_engine}\n\n"
        f"> アップロード前に video.mp4 を再生し、数値・固有名詞・誤読を確認してください。\n"
    )
    (out_dir / "upload.md").write_text(upload_md, encoding="utf-8")

    return metadata
