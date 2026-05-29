import pytest

from investment_shorts.script.model import VideoScript


def test_from_json_plain():
    raw = '{"title":"t","hook":"h","narration":"n","bullets":["a","b"],"hashtags":["#x"]}'
    s = VideoScript.from_json(raw)
    assert s.title == "t"
    assert s.bullets == ["a", "b"]
    assert s.hashtags == ["#x"]


def test_from_json_with_code_fence_and_noise():
    raw = "ここに台本です:\n```json\n{\"title\": \"T\", \"narration\": \"N\"}\n```\nおわり"
    s = VideoScript.from_json(raw)
    assert s.title == "T"
    assert s.narration == "N"


def test_from_json_strips_empty_bullets():
    raw = '{"title":"t","bullets":["a","  ",""]}'
    s = VideoScript.from_json(raw)
    assert s.bullets == ["a"]


def test_from_json_invalid_raises():
    with pytest.raises(ValueError):
        VideoScript.from_json("no json here")
