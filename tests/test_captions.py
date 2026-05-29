from investment_shorts.video.captions import assign_timings, split_text


def test_split_on_punctuation():
    text = "今日は上昇。明日は不明。"
    segs = split_text(text)
    assert segs == ["今日は上昇。", "明日は不明。"]


def test_long_chunk_is_wrapped():
    text = "あ" * 60
    segs = split_text(text, max_chars=24)
    assert all(len(s) <= 24 for s in segs)
    assert "".join(segs) == text


def test_assign_timings_distributes_total():
    segs = ["短い", "とても長い文章ですよ"]
    timed = assign_timings(segs, total_duration=10.0)
    assert len(timed) == 2
    assert timed[0].start == 0.0
    # 長い方が表示時間が長い
    assert timed[1].duration > timed[0].duration
    # 合計が総尺を超えない
    assert timed[-1].start + timed[-1].duration <= 10.0 + 1e-6


def test_empty_text():
    assert split_text("") == []
    assert assign_timings([], 10.0) == []
