# 投資ショート動画 自動生成パイプライン

YouTube ショート / TikTok 向けの「相場ニュース要約」縦型動画を**フル自動生成**し、
**手動アップロード用のレビューフォルダ**に出力する半自動パイプラインです。

将来的に「猫系の癒しコンテンツ」など別ジャンルを足せるよう、ジャンル横断で使える
共通基盤（データ取得 → 台本生成 → 音声合成 → 動画合成 → 出力）として設計しています。

```
データ取得 ──> 台本生成 ──> 音声合成(TTS) ──> 縦型動画合成 ──> output/ に出力
(相場/ニュース)  (LLM/Claude)   (edge-tts等)      (ffmpeg/moviepy)   + メタdata.json
```

## 特徴

- **フル自動**: 当日の相場データとニュース見出しを取得し、台本→音声→動画まで自動生成。
- **半自動投稿**: 動画は `output/<日付>/` に書き出すだけ。中身を確認してから自分で YouTube/TikTok にアップロード。
- **縦型 9:16 (1080x1920)**: ショート / TikTok 規格。30〜60秒想定。
- **差し替え可能な構成**: TTS エンジン・LLM プロバイダ・背景素材を設定で切り替え可能。
- **オフライン・フォールバック**: API キーが無い場合もテンプレート台本＋無音/簡易TTSでパイプラインが通る。

## クイックスタート

```bash
# 1. 依存パッケージ
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# ffmpeg が必要 (Ubuntu: sudo apt install ffmpeg / Mac: brew install ffmpeg)

# 2. 設定
cp .env.example .env        # APIキー等を記入（無くても動作はする）
#  config/config.yaml で銘柄・TTS・色などを調整

# 3. 実行（当日の相場ニュース要約を1本生成）
python -m investment_shorts.main run

# 出力を確認
ls output/$(date +%Y-%m-%d)/
#   video.mp4        … アップロード用の完成動画
#   script.txt       … 読み上げ台本
#   metadata.json    … タイトル/説明/ハッシュタグ等（コピペ用）
#   thumbnail.png    … サムネ候補（1枚目フレーム）
```

## ディレクトリ構成

```
src/investment_shorts/
  config.py          設定の読み込み（config.yaml + .env）
  pipeline.py        全体オーケストレーション
  main.py            CLIエントリポイント
  data/
    market.py        相場データ取得（yfinance）
    news.py          ニュース見出し取得（RSS）
  script/
    generator.py     台本生成（Claude / テンプレートfallback）
    prompts.py       プロンプト
    model.py         台本のデータモデル
  tts/
    base.py          TTSインターフェース
    edge.py          edge-tts（無料・日本語）
    gtts_engine.py   gTTS（フォールバック）
    silent.py        無音（最終フォールバック）
  video/
    composer.py      moviepyで縦型動画合成
    captions.py      字幕の分割・タイミング
  output.py          レビューフォルダへの書き出し
assets/
  backgrounds/       背景画像・動画
  bgm/               BGM
  fonts/             フォント
output/              生成物（git管理外）
config/config.yaml   設定
```

## 投稿フロー（半自動）

1. `python -m investment_shorts.main run` を1日1回実行（手動 or cron）。
2. `output/<日付>/` の `video.mp4` を再生して内容・誤読・表現をチェック。
3. 問題なければ `metadata.json` のタイトル/説明/ハッシュタグをコピーして、
   YouTube Shorts と TikTok にそれぞれ手動アップロード。

> ⚠️ **投資情報の注意**: 本パイプラインが生成するのは一般的な相場の要約・解説であり、
> 投資助言ではありません。各動画には自動で免責テロップ/説明文を付与します。
> 数値・固有名詞は必ず人間が確認してから投稿してください。

## 設定（config/config.yaml）

主要な設定項目は `config/config.yaml` のコメントを参照してください。
TTS エンジン、対象銘柄/指数、ニュースソース、動画の色・フォント・尺などを変更できます。

## ロードマップ

- [x] 相場ニュース要約のフル自動生成 → レビュー出力（半自動投稿）
- [ ] YouTube Data API / TikTok Content Posting API での自動アップロード
- [ ] 猫系癒しコンテンツ・ジェネレータ（同じ基盤を再利用）
- [ ] 投稿スケジューラ / 実績トラッキング
