# 実験の記録と成果物の共有

## 認証管理

要件は Python 3.11 以上、Drive 操作を使う場合は rclone 1.70.3 以上です。詳細は [hac-core README](https://github.com/hardcore-ai-club/hac-core#readme) を参照してください。

- `hac-core` は `~/.config/hac-core/.env`（Windows は `%USERPROFILE%\.config\hac-core\.env`）だけを読み込み、プロセス環境変数を優先します（カレントディレクトリの `.env` は読まれません）。Linux / macOS では `chmod 600 ~/.config/hac-core/.env` にします。
- Google Drive 用のリモートは `rclone config` で種別 `drive`、名前を既定の `gdrive` にして OAuth 認証を済ませます（別名を使う場合は `HAC_RCLONE_REMOTE` に合わせます）。Linux / macOS では `rclone.conf` も `chmod 600` にします。
- チーム共通値（`MLFLOW_TRACKING_URI`、`CF_ACCESS_CLIENT_ID`、`CF_ACCESS_CLIENT_SECRET`、`HAC_DRIVE_FOLDER_ID`）は非公開経路で配布し、公開しません。Cloudflare Access 利用時は `https://` の URI と ID・シークレットを同じ設定元にそろえます。
- 各自管理の認証（`HAC_USER`、`HAC_RCLONE_REMOTE`、Google Drive OAuth、`rclone.conf`、Kaggle 認証、Hugging Face トークン等）は共有せず、Private リポジトリであってもコード・`outputs/`・Drive・コマンド引数・ログへ出さないようにします。

## 実験管理（hac-core）

認証後にリポジトリのルートで実行します。実験例ではフォルダ名が Run 名になり、実行ごとに新しい Run ID が発行されます。

```bash
uv run hac doctor
uv run python experiments/261218_smoke/run.py --track
```

出力先は `outputs/<実験名>-<実行ごとの一意な文字列>/` のように実行単位で分けます。[実験例](../../experiments/261218_smoke/run.py) の `experiment_name()` は `HAC_EXPERIMENT`、`origin` のリポジトリ名、作業フォルダ名の順に Experiment 名を決めます。

小容量のパラメータやメトリクスは標準 `mlflow` に記録します。モデル重みや OOF 予測などの大容量ファイル・フォルダだけ `hac.save_artifact` または `uv run hac save` で Google Drive へ保存します（サイズによる自動振り分けはありません）。

Drive の保存先は全コンペ共通の親フォルダ `mlflow` 配下の `mlflow/<Experiment 名>/<Run ID>/<SHA256>/<ファイル名またはフォルダ名>/...` です。マイドライブの共有フォルダではアップロードした人の容量を消費するため、不要な巨大チェックポイントは保存しません。

```bash
uv run hac save <run-id> outputs/261218_smoke-xxxx/predictions.csv   # ファイル 1 件を保存
uv run hac save <run-id> outputs/model                        # フォルダ 1 件を保存
uv run hac list <run-id>
uv run hac fetch <run-id> outputs/restored                    # 未作成・Git 管理外のパスへ全件復元
uv run hac fetch <run-id> outputs/restored_model --name model # ファイルまたはトップのフォルダ 1 件を復元
```

## 考察と提出

同じ問いを検証する seed・fold・パラメータ違いは同じフォルダで扱います。個々の数値は MLflow に残し、[実験の README](../../experiments/261218_smoke/README.md) には判断に使った Run ID と結論をまとめます。失敗も次の判断に役立つものを残します。追跡しなかった場合は「未記録」とし、再現コマンドと条件を添えます。

提出前に `sample_submission.csv` と ID・行数・列名・欠損・並び順を照合し、提出ごとに [提出履歴](../submissions.md) へ 1 行追記します。

## 困ったとき

| 症状 | 確認と対処 |
|---|---|
| `uv run hac doctor` が失敗する | `~/.config/hac-core/.env` の場所と値、rclone 1.70.3 以上、`HAC_RCLONE_REMOTE` に末尾の `:` がないか、Cloudflare Access 利用時は URI と両認証情報が同じ設定元かを確認する |
| Drive 保存が途中で失敗した | 変更していない同じファイルまたはフォルダのまま、同じ Run ID で `uv run hac save <run-id> <path>` を再実行する。別内容を保存する場合は名前か Run を分ける |
| `uv run hac fetch` が拒否される | 既存パスではなく `outputs/restored` のような未作成かつ Git 管理外のパスを指定する |
| テストが失敗する | `uv sync --locked` で依存をそろえ、`uv run python -m unittest discover -s tests` のエラー箇所を確認する |
