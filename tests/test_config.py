from investment_shorts.config import load_config


def test_load_default_config():
    cfg = load_config()
    assert cfg.video["width"] == 1080
    assert cfg.video["height"] == 1920
    assert isinstance(cfg.market["symbols"], list)
    assert "disclaimer" in cfg.script


def test_missing_config_falls_back_to_defaults(tmp_path):
    missing = tmp_path / "nope.yaml"
    cfg = load_config(missing)
    # デフォルトだけで主要キーが揃う
    assert cfg.video["fps"] == 30
    assert cfg.output["dir"] == "output"


def test_model_resolution_order(monkeypatch):
    cfg = load_config()
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    cfg.script["model"] = ""
    assert cfg.anthropic_model  # 何らかのデフォルトが返る
    cfg.script["model"] = "my-model"
    assert cfg.anthropic_model == "my-model"
