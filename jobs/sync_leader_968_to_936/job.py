from common.config import Config
from common.kintone import fetch_all_records, update_records
from .logic import build_leader_map, build_update_records

SOURCE_APP = 968
TARGET_APP = 936
LINE_FIELD = "ライン名"
LEADER_FIELD = "リーダー"


def run(config: Config, *, apply: bool) -> None:
    """App 968のライン別リーダーをApp 936に同期する。"""
    print(f"取得元: App {SOURCE_APP}")
    print(f"更新先: App {TARGET_APP}")
    source = fetch_all_records(config.domain, SOURCE_APP, config.tokens[SOURCE_APP],
                               [LINE_FIELD, LEADER_FIELD])
    print(f"App {SOURCE_APP} 取得: {len(source)}件")
    leader_map = build_leader_map(source, LINE_FIELD, LEADER_FIELD)
    print(f"マスタライン数: {len(leader_map)}")
    target = fetch_all_records(config.domain, TARGET_APP, config.tokens[TARGET_APP],
                               ["$id", "$revision", LINE_FIELD, LEADER_FIELD])
    print(f"App {TARGET_APP} 取得: {len(target)}件")
    updates = build_update_records(target, leader_map, LINE_FIELD, LEADER_FIELD)
    print(f"更新対象: {len(updates)}件 / 更新対象外: {len(target) - len(updates)}件")
    if not apply:
        print("ドライラン完了（更新していません）。")
        return
    updated = update_records(config.domain, TARGET_APP, config.tokens[TARGET_APP], updates)
    print(f"同期完了: {updated}件更新")
