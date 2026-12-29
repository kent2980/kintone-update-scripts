"""kintone更新ジョブの実行窓口。"""

import argparse
import sys
from pathlib import Path

from common.config import load_config
from common.kintone import KintoneApiError
from jobs.registry import JOBS

ENV_PATH = Path(__file__).resolve().parent / ".env"


def main(argv: list[str] | None = None) -> int:
    jobs = {job.name: job for job in JOBS}
    parser = argparse.ArgumentParser(description="kintone更新ジョブ", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="利用可能なジョブを表示")
    run = commands.add_parser("run", help="更新対象を確認、または更新を実行", allow_abbrev=False)
    run.add_argument("job", choices=jobs, help="実行するジョブ名")
    run.add_argument("--apply", action="store_true", help="実際に更新する（省略時は確認のみ）")
    args = parser.parse_args(argv)

    if args.command == "list":
        print("利用可能なジョブ")
        for job in jobs.values():
            print(f"  {job.name}  {job.description}")
        return 0

    job = jobs[args.job]
    print(f"ジョブ: {job.name}")
    print(f"実行モード: {'APPLY' if args.apply else 'DRY RUN'}")
    try:
        config = load_config(ENV_PATH, job.app_ids)
        job.run(config, apply=args.apply)
    except (KintoneApiError, ValueError, OSError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
