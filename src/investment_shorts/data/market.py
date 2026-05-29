"""相場データの取得（yfinance）。

ネットワークや yfinance が使えない場合は空リストを返し、
パイプライン全体は停止させない（ニュースのみの台本にフォールバック可能）。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

log = logging.getLogger(__name__)


@dataclass
class Quote:
    """1銘柄の最新値と前日比。"""

    ticker: str
    label: str
    price: float
    change: float          # 前日終値からの変化量
    change_pct: float      # 同 変化率(%)

    @property
    def direction(self) -> str:
        if self.change_pct > 0:
            return "up"
        if self.change_pct < 0:
            return "down"
        return "flat"

    @property
    def arrow(self) -> str:
        return {"up": "▲", "down": "▼", "flat": "→"}[self.direction]

    def format_line(self) -> str:
        """台本/テロップ用の1行表現。例: 日経平均 ▲1.2% (38,500)"""
        sign = "+" if self.change_pct > 0 else ""
        return f"{self.label} {self.arrow} {sign}{self.change_pct:.2f}%"


def fetch_quotes(symbols: list[dict]) -> list[Quote]:
    """設定の symbols から最新の Quote 一覧を取得する。

    symbols: [{"ticker": "^N225", "label": "日経平均"}, ...]
    """
    if not symbols:
        return []
    try:
        import yfinance as yf
    except ImportError:
        log.warning("yfinance 未導入のため相場データをスキップします。")
        return []

    quotes: list[Quote] = []
    for item in symbols:
        ticker = item.get("ticker")
        label = item.get("label", ticker)
        if not ticker:
            continue
        try:
            quote = _fetch_one(yf, ticker, label)
            if quote is not None:
                quotes.append(quote)
        except Exception as exc:  # 1銘柄の失敗で全体を止めない
            log.warning("相場取得に失敗 %s: %s", ticker, exc)
    return quotes


def _fetch_one(yf, ticker: str, label: str) -> Quote | None:
    """直近2営業日の終値から前日比を算出する。"""
    hist = yf.Ticker(ticker).history(period="5d", interval="1d")
    closes = hist["Close"].dropna() if hist is not None and "Close" in hist else None
    if closes is None or len(closes) < 2:
        return None
    price = float(closes.iloc[-1])
    prev = float(closes.iloc[-2])
    change = price - prev
    change_pct = (change / prev * 100.0) if prev else 0.0
    return Quote(
        ticker=ticker,
        label=label,
        price=round(price, 2),
        change=round(change, 2),
        change_pct=round(change_pct, 2),
    )


def top_movers(quotes: list[Quote], n: int) -> list[Quote]:
    """変化率の絶対値が大きい順に n 件返す。"""
    return sorted(quotes, key=lambda q: abs(q.change_pct), reverse=True)[:n]
