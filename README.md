# kintone更新スクリプト

Python 3.10以上の標準ライブラリで動作します。PowerShellでリポジトリのルートに移動して実行してください。

## 実行方法

ジョブ一覧とヘルプは設定ファイルなしで確認できます。

```powershell
python main.py list
python main.py --help
python main.py run --help
```

| ジョブ | 処理内容 |
|---|---|
| `sync-leader-968-to-936` | [リーダー同期（968 → 936）の仕様と必要な権限](jobs/sync_leader_968_to_936/README.md) |

### 初回設定

既存の `.env` はそのまま使用できます。未作成の場合のみ、次のコマンドでコピーします。

```powershell
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
```

`.env` に `KINTONE_DOMAIN`（ホスト名のみ）と各ジョブが使う `KINTONE_API_TOKEN_<アプリID>` を設定します。
UTF-8のKEY=VALUE形式で記述してください。変数展開と行末コメントには対応していません。
トークン設定後はkintoneでアプリ設定を反映してください。`.env` はGitに登録しないでください。

### 更新件数を確認する

```powershell
python main.py run sync-leader-968-to-936
```

ドライランでも実際にレコードを取得します。レコードの更新は行いません。

### 実際に更新する

```powershell
python main.py run sync-leader-968-to-936 --apply
```

実行時に再取得して差分を計算するため、確認時から件数が変わる場合があります。

## 旧コマンドとタスクスケジューラの移行

従来の `python main.py --dry-run` は上記の確認コマンドに、`python main.py` は更新コマンドに置き換えてください。
旧コマンドは終了コード2で停止します。

Windowsタスクスケジューラで定期更新する場合は、操作の「プログラム/スクリプト」にPython実行ファイルの絶対パスを指定します。
「引数の追加」は次の例のパスを実際の配置先に変更してください。

```text
"C:\path\to\kintone-update-scripts\main.py" run sync-leader-968-to-936 --apply
```

`.env` は常に `main.py` と同じフォルダーから読み込みます。終了コードは正常時が0、設定・処理エラーが1、引数エラーが2です。

## 開発とテスト

```powershell
python -m unittest discover -v
```

テストはAPIをモックします。[設計とジョブ追加手順](DESIGN.md)も参照してください。

## 公式API仕様

- https://cybozu.dev/ja/kintone/docs/rest-api/records/get-cursor/
- https://cybozu.dev/ja/kintone/docs/rest-api/records/update-records/
- https://cybozu.dev/ja/kintone/docs/overview/field-types/
