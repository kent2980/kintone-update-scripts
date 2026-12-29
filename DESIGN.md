# 設計とジョブ追加手順

## 構成

- `main.py` は引数解析、一覧表示、設定読み込み、ジョブ呼び出し、終了コードを担当します。
- `common/config.py` の `load_config(path, app_ids)` は、指定アプリのトークンだけを検証し、`Config(domain, tokens)` を返します。`tokens` のキーは整数のアプリIDです。
- `common/kintone.py` はREST API通信、カーソルによる全件取得、100件単位の更新を担当します。レコード型は `Record = dict[str, Any]` です。
- `jobs/registry.py` の `JOBS` に登録したジョブだけが実行対象です。インポート時に設定取得やAPI通信は行いません。

## ジョブを追加する

1. `jobs/<処理名>_<取得元ID>_to_<更新先ID>/` を作成し、空の `__init__.py` を置きます。[リーダー同期](jobs/sync_leader_968_to_936/README.md)が実装例です。
2. `logic.py` に照合条件と更新データの組み立てを実装し、通信から分離します。
3. `job.py` にアプリIDとフィールドコードを定義し、`run(config: Config, *, apply: bool) -> None` を実装します。認証には `config.tokens[app_id]` を使います。取得と差分計算後に件数を表示し、`apply=False` なら更新前に戻ります。
4. 更新時は対象レコードのリビジョンを含めます。エラーは `KintoneApiError`、`ValueError`、`OSError` として呼び出し元に伝えます。成功済みのバッチは取り消されません。
5. レジストリに `Job(name, description, app_ids, run)` を追加します。名前はディレクトリ名のアンダースコアをハイフンに置き換えた一意の文字列、`app_ids` は必要なアプリIDのタプル、`run` は実行関数です。
6. ジョブのREADMEに権限・照合条件・空欄や重複時の動作を記載し、ルートの一覧と `.env.example` を更新します。実際のトークンは `.env` にだけ設定します。
7. `tests/jobs/` に業務ルールとドライラン・更新のテストを追加します。APIはモックし、`python -m unittest discover -v` と `python main.py list` で確認します。
