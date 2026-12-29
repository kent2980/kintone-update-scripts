import json
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

Record = dict[str, Any]


class KintoneApiError(RuntimeError):
    """kintone APIの通信・応答・更新エラーを表す。"""


def api_request(
    domain: str,
    api_token: str,
    method: str,
    endpoint: str,
    *,
    payload: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """指定したkintone REST APIをトークン認証で呼び出す。

    Args:
        domain: HTTPS接続先のホスト名。
        api_token: 対象アプリのAPIトークン。
        method: HTTPメソッド。
        endpoint: /k/v1/から始まるAPIパス。
        payload: JSONリクエストボディ。不要な場合はNone。
        params: URLクエリパラメーター。不要な場合はNone。
    Returns:
        JSONオブジェクト形式のレスポンス。
    Raises:
        KintoneApiError: 通信に失敗した場合やAPIエラー、不正な応答。
    副作用: HTTPS通信を行う。POST/PUT/DELETEはサーバー状態を変更し得る。
    """
    url = f"https://{domain}{endpoint}"
    if params:
        url += "?" + urlencode(params)
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(url, data=data, headers=headers, method=method)
    # リダイレクトが発生しても認証トークンを別URLへ引き継がない。
    request.add_unredirected_header("X-Cybozu-API-Token", api_token)
    try:
        with urlopen(request, timeout=60) as response:
            body = json.load(response)
    except HTTPError as exc:
        try:
            error = json.load(exc)
            details = f"{error.get('code', '')} {error.get('message', '')}"
        except (ValueError, AttributeError, OSError):
            details = ""
        finally:
            exc.close()
        raise KintoneApiError(
            f"{method} {endpoint}: HTTP {exc.code} {details}".strip()
        ) from exc
    except (URLError, OSError, ValueError) as exc:
        raise KintoneApiError(f"{method} {endpoint}: 通信または応答エラー: {exc}") from exc
    if not isinstance(body, dict):
        raise KintoneApiError(f"{method} {endpoint}: JSONオブジェクトが返されませんでした。")
    return body


def fetch_all_records(
    domain: str, app_id: int, api_token: str, fields: list[str]
) -> list[Record]:
    """カーソルAPIで指定アプリの全レコードを500件ずつ取得する。

    Args:
        domain: kintoneのホスト名。
        app_id: 取得対象アプリID。
        api_token: 取得対象アプリの閲覧権限付きトークン。
        fields: 取得対象フィールドコードの配列。空配列は全フィールド。
    Returns:
        レコード配列。0件なら空配列。
    Raises:
        KintoneApiError: カーソルの作成・取得に失敗した場合。
    副作用: カーソルを作成し、取得失敗時に削除を試みる。
    """
    endpoint = "/k/v1/records/cursor.json"
    payload: dict[str, Any] = {"app": app_id, "size": 500}
    if fields:
        payload["fields"] = fields
    created = api_request(domain, api_token, "POST", endpoint, payload=payload)
    cursor_id = created.get("id")
    if not isinstance(cursor_id, str) or not cursor_id:
        raise KintoneApiError(f"App {app_id}: カーソルIDが取得できませんでした。")

    records: list[Record] = []
    completed = False
    try:
        while True:
            page = api_request(domain, api_token, "GET", endpoint, params={"id": cursor_id})
            batch = page.get("records")
            has_next = page.get("next")
            if not isinstance(batch, list) or not isinstance(has_next, bool):
                raise KintoneApiError(f"App {app_id}: カーソル応答が不正です。")
            records.extend(batch)
            if not has_next:
                completed = True  # 最終ページ取得時点でカーソルは自動削除される。
                return records
    finally:
        if not completed:
            try:
                api_request(domain, api_token, "DELETE", endpoint, params={"id": cursor_id})
            except KintoneApiError:
                print(f"警告: App {app_id}のカーソル削除に失敗しました。", file=sys.stderr)


def update_records(
    domain: str, app_id: int, api_token: str, records: list[Record]
) -> int:
    """更新用レコード配列を100件ずつ対象アプリへ反映する。

    Args:
        domain: kintoneのホスト名。
        app_id: 更新対象アプリID。
        api_token: 更新対象アプリの編集権限付きトークン。
        records: レコードID・リビジョン・更新値を含む配列。
    Returns:
        成功したレコード件数。空配列の場合は0。
    Raises:
        KintoneApiError: API更新に失敗した場合。先行成功件数をエラーに含める。
    副作用: レコード更新。失敗より前に成功したバッチはロールバックしない。
    """
    updated = 0
    for offset in range(0, len(records), 100):
        batch = records[offset:offset + 100]
        try:
            api_request(domain, api_token, "PUT", "/k/v1/records.json",
                        payload={"app": app_id, "records": batch})
        except KintoneApiError as exc:
            raise KintoneApiError(
                f"App {app_id}: 成功確認済み {updated}件 / {len(records)}件。"
                f"以降の更新を停止しました。{exc}"
            ) from exc
        updated += len(batch)
        print(f"更新進捗: {updated}/{len(records)}件")
    return updated
