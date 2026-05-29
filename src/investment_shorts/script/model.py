"""台本のデータモデル。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class VideoScript:
    """1本のショート動画分の台本と投稿メタデータ。"""

    title: str                       # 動画タイトル（メタデータ用）
    hook: str                        # 冒頭2〜3秒のフック（テロップ強調）
    narration: str                   # 読み上げ本文（フック含む通し原稿）
    bullets: list[str] = field(default_factory=list)  # 画面に出す要点テロップ
    description: str = ""            # 投稿説明文
    hashtags: list[str] = field(default_factory=list)
    disclaimer: str = ""             # 免責（末尾テロップ・説明欄）

    def full_narration(self) -> str:
        """免責は読み上げず、本文のみを返す。"""
        return self.narration.strip()

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "hook": self.hook,
            "narration": self.narration,
            "bullets": self.bullets,
            "description": self.description,
            "hashtags": self.hashtags,
            "disclaimer": self.disclaimer,
        }

    @classmethod
    def from_json(cls, raw: str) -> "VideoScript":
        """LLM出力のJSON文字列から生成（前後の余分なテキストを許容）。"""
        data = _extract_json(raw)
        return cls(
            title=str(data.get("title", "")).strip(),
            hook=str(data.get("hook", "")).strip(),
            narration=str(data.get("narration", "")).strip(),
            bullets=[str(b).strip() for b in data.get("bullets", []) if str(b).strip()],
            description=str(data.get("description", "")).strip(),
            hashtags=[str(h).strip() for h in data.get("hashtags", []) if str(h).strip()],
            disclaimer=str(data.get("disclaimer", "")).strip(),
        )


def _extract_json(raw: str) -> dict:
    """文字列から最初の JSON オブジェクトを抽出して辞書化する。"""
    raw = raw.strip()
    # ```json ... ``` のコードフェンスを除去
    if raw.startswith("```"):
        raw = raw.split("```", 2)[1] if raw.count("```") >= 2 else raw.strip("`")
        if raw.lstrip().lower().startswith("json"):
            raw = raw.lstrip()[4:]
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("台本JSONを抽出できませんでした。")
    return json.loads(raw[start : end + 1])
