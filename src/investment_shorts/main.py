"""CLI エントリポイント。

使い方:
  python -m investment_shorts.main run                 当日の動画を生成
  python -m investment_shorts.main run --no-video      動画合成を省略（台本/音声のみ）
  python -m investment_shorts.main run --config path    設定ファイルを指定
"""
from __future__ import annotations

import argparse
import logging
import sys


def _setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="investment_shorts",
        description="投資ショート動画を自動生成しレビューフォルダに出力する。",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="動画を1本生成する")
    run_p.add_argument("--config", default=None, help="config.yaml のパス")
    run_p.add_argument(
        "--no-video", action="store_true", help="動画合成を省略（台本/音声のみ）"
    )
    run_p.add_argument("-v", "--verbose", action="store_true", help="詳細ログ")

    args = parser.parse_args(argv)

    if args.command == "run":
        _setup_logging(args.verbose)
        # import を遅延させ、--help を軽くする
        from .pipeline import run as run_pipeline

        result = run_pipeline(config_path=args.config, skip_video=args.no_video)
        print("\n生成完了:")
        print(f"  出力先 : {result.out_dir}")
        print(f"  動画   : {result.video_path if not args.no_video else '(skip)'}")
        print(f"  タイトル: {result.script.title}")
        print(f"  TTS    : {result.tts_engine}")
        print(f"\nアップロード前に video.mp4 と script.txt を必ず確認してください。")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
