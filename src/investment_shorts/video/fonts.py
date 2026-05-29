"""日本語対応フォントの探索。"""
from __future__ import annotations

from pathlib import Path

# よくある CJK フォントの設置先候補（OS横断）
_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",  # macOS
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "C:/Windows/Fonts/meiryo.ttc",                      # Windows
    "C:/Windows/Fonts/YuGothB.ttc",
]


def find_font(preferred: str = "") -> str:
    """利用可能な日本語フォントのパスを返す。見つからなければ空文字。"""
    if preferred and Path(preferred).exists():
        return preferred

    # リポジトリ同梱フォント (assets/fonts) を最優先で探索
    repo_fonts = Path(__file__).resolve().parents[3] / "assets" / "fonts"
    if repo_fonts.exists():
        for ext in ("*.ttf", "*.otf", "*.ttc"):
            for f in sorted(repo_fonts.glob(ext)):
                return str(f)

    for cand in _CANDIDATES:
        if Path(cand).exists():
            return cand
    return ""
