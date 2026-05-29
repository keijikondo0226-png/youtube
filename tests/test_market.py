from investment_shorts.data.market import Quote, top_movers


def _q(label, pct):
    return Quote(ticker=label, label=label, price=100.0, change=pct, change_pct=pct)


def test_direction_and_arrow():
    assert _q("a", 1.0).direction == "up"
    assert _q("a", -1.0).direction == "down"
    assert _q("a", 0.0).direction == "flat"
    assert _q("a", 1.0).arrow == "▲"


def test_format_line_sign():
    assert "+2.50%" in _q("日経", 2.5).format_line()
    assert "-1.20%" in _q("ドル円", -1.2).format_line()


def test_top_movers_by_abs_change():
    quotes = [_q("a", 0.5), _q("b", -3.0), _q("c", 1.5)]
    movers = top_movers(quotes, 2)
    assert [m.label for m in movers] == ["b", "c"]
