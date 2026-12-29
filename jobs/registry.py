"""CLIで選択できるジョブの定義。"""

from dataclasses import dataclass
from typing import Protocol

from common.config import Config
from .sync_leader_968_to_936 import job as sync_leader


class Runner(Protocol):
    def __call__(self, config: Config, *, apply: bool) -> None: ...


@dataclass(frozen=True)
class Job:
    name: str
    description: str
    app_ids: tuple[int, ...]
    run: Runner


JOBS = (
    Job(
        name="sync-leader-968-to-936",
        description="リーダー同期（App 968 → App 936）",
        app_ids=(sync_leader.SOURCE_APP, sync_leader.TARGET_APP),
        run=sync_leader.run,
    ),
)
