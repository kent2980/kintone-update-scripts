import re

from common.kintone import Record

LeaderMap = dict[str, list[str]]


def normalize_line_name(line_name: str) -> str:
    """AT＋数字をA＋数字に正規化し、それ以外はそのまま返す。

    Args:
        line_name: 照合対象ライン名（文字列）。
    Returns:
        正規化した照合キー。例: AT29 → A29。空文字は空文字。
    副作用: なし。
    """
    match = re.fullmatch(r"AT([0-9]+)", line_name)
    return "A" + match.group(1) if match else line_name


def get_user_codes(record: Record, field: str) -> list[str]:
    """ユーザー選択フィールドからユーザーコードだけを取得する。

    Args:
        record: kintoneから取得した1レコード。
        field: ユーザー選択フィールドのフィールドコード。
    Returns:
        ユーザーコード配列。未選択時は空配列。
    Raises:
        ValueError: フィールド欠落、型違い、不正なコード。
    副作用: なし。
    """
    entry = record.get(field)
    if not isinstance(entry, dict) or entry.get("type") != "USER_SELECT":
        raise ValueError(f"ユーザー選択フィールド「{field}」を取得できません。")
    users = entry.get("value")
    if not isinstance(users, list):
        raise ValueError(f"「{field}」の値が配列ではありません。")
    codes: list[str] = []
    for user in users:
        code = user.get("code") if isinstance(user, dict) else None
        if not isinstance(code, str) or not code:
            raise ValueError(f"「{field}」に不正なユーザーコードがあります。")
        codes.append(code)
    return codes


def build_leader_map(
    records: list[Record], line_field: str, leader_field: str
) -> LeaderMap:
    """取得元レコードを正規化ライン名とリーダーコードの辞書に変換する。

    Args:
        records: 取得元の全レコード。
        line_field: ライン名のフィールドコード。
        leader_field: ユーザー選択のフィールドコード。
    Returns:
        ライン別ユーザーコード配列。対象なしの場合は空辞書。
    Raises:
        ValueError: フィールド不正、または同一ラインでリーダー設定が競合する場合。
    前提: 空のライン名は除外し、空のリーダー配列は有効な値として扱う。
    副作用: なし。
    """
    mapping: LeaderMap = {}
    for record in records:
        entry = record.get(line_field)
        line = entry.get("value") if isinstance(entry, dict) else None
        if isinstance(entry, dict) and "value" in entry and line is None:
            continue  # 未選択のドロップダウンなど
        if not isinstance(line, str):
            raise ValueError(f"ライン名フィールド「{line_field}」を取得できません。")
        if not line:
            continue
        key = normalize_line_name(line)
        codes = get_user_codes(record, leader_field)
        if key in mapping:
            if set(mapping[key]) != set(codes):
                raise ValueError(f"取得元でライン「{key}」のリーダー設定が競合しています。")
        else:
            mapping[key] = codes
    return mapping


def build_update_records(
    records: list[Record], leader_map: LeaderMap, line_field: str, leader_field: str
) -> list[Record]:
    """照合先の全レコードからユーザーコードに差分がある更新データを生成する。

    Args:
        records: 更新先レコード（$idと$revisionを含む）。
        leader_map: 正規化済みライン別のリーダーコード辞書。
        line_field: ライン名のフィールドコード。
        leader_field: ユーザー選択のフィールドコード。
    Returns:
        PUT /records.json用のレコード配列。差分なしなら空配列。
    Raises:
        ValueError: 必要なフィールドやID・リビジョンが欠落している場合。
    前提: マスタにないラインは変更しない。ユーザーコードの順序は比較しない。
    副作用: なし。入力レコードを変更しない。
    """
    updates: list[Record] = []
    for record in records:
        entry = record.get(line_field)
        line = entry.get("value") if isinstance(entry, dict) else None
        if isinstance(entry, dict) and "value" in entry and line is None:
            continue  # 未選択のドロップダウンなど
        if not isinstance(line, str):
            raise ValueError(f"ライン名フィールド「{line_field}」を取得できません。")
        key = normalize_line_name(line)
        if not key or key not in leader_map:
            continue
        desired = leader_map[key]
        current = get_user_codes(record, leader_field)
        if set(desired) == set(current):
            continue
        record_id = record.get("$id", {}).get("value")
        revision = record.get("$revision", {}).get("value")
        if not isinstance(record_id, str) or not record_id.isdecimal():
            raise ValueError("更新対象のレコードIDが取得できません。")
        if not isinstance(revision, str) or not revision.isdecimal():
            raise ValueError(f"レコード {record_id} のリビジョンが取得できません。")
        updates.append({
            "id": record_id,
            "revision": revision,
            "record": {leader_field: {"value": [{"code": code} for code in desired]}},
        })
    return updates
