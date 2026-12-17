# 研究室 Slurm GPU

[Lab Submit](../../.github/workflows/lab-submit.yml) は Slurm がジョブを受理したら終了します。**Actions の成功は投入成功を意味します。** 実験の進捗と結果は [MLflow](tracking.md) で確認します。SSH や Slurm Web UI は不要です。

## 初期設定

- 管理者は Organization の Runner group で許可する Private リポジトリだけを選び、対象の Linux Runner に `lab-gpu` ラベルを設定します。Workflow は Private 限定です。ラベルは実行先の指定で、アクセス制御は Runner group が担います。
- 同じ Linux アカウントとホームを使う Runner に `git`、`python3`、`uv`、Slurm CLI が必要です。データは一度準備すれば、同じリポジトリの全ジョブで再利用できます。
- 実験コードはこのアカウントの認証情報や他の実験にアクセスできます。信頼できる人とコードに限定し、引数・ログに秘密値を出さないでください。ログはリポジトリの閲覧者にも見えます。

## データの準備

研究室の実行アカウントが対象データにアクセスできる場合、[取得設定](../../configs/datasets.toml) を push してから次を一度投入します。固定 GPU 枠を使うため、管理者が事前に配置した場合は不要です。

```bash
gh workflow run lab-submit.yml --ref main -f script=scripts/download_data.py -f args_json='["--only","raw,features"]'
```

この準備処理は MLflow Run を作成しません。学習前に管理者が取得完了を確認します。メンバーの個人トークンは Actions に渡しません。

## 投入

GitHub の Actions → Lab Submit → Run workflow か、push 後に次を実行します。投入スクリプトは Workflow のブランチ、実験コードは指定した完全な SHA（省略時は Workflow と同じコミット）から読みます。

```bash
gh workflow run lab-submit.yml --ref main \
  -f commit_sha="$(git rev-parse HEAD)" \
  -f script=experiments/261218_smoke/run.py \
  -f args_json='["--track"]'
```

実験ごとに `script` と文字列配列の `args_json` を指定します。引数なしは `[]` です。投入した Actions の Summary にある **Slurm ジョブ ID** を控えます。

GPU 1 基、CPU 12、RAM 32 GB、`--qos=background` で投入します。研究室の background 枠は Linux ユーザーごとに GPU 1 基です。同じアカウントの全コンペで合計 1 件が実行でき、残りは Slurm で待ちます。実行時間は Slurm の設定に従います。

## 進捗と終了の確認

MLflow でリポジトリ名の Experiment を開きます。[実験例](../../experiments/261218_smoke/run.py) では `--track` を付けると、フォルダ名が Run 名、Slurm ジョブ ID が `slurm.job_id` タグになります。長い学習では計算前に `hac.start_run` を開始し、各 epoch の指標を `mlflow.log_metric` で記録して、必要な成果物を保存してから Run を閉じます。

- `FINISHED` は追跡対象の処理が正常に終わったことを示します。例外で Run を抜けると `FAILED` になります。
- 待機中や環境構築中は Run がありません。開始前の失敗も同じように見えます。強制終了では `RUNNING` が残ることがあります。
- 停止やログ調査は Slurm ジョブ ID と Actions の実行 URL を管理者に伝えて依頼します。投入後に Actions をキャンセルしても実験は止まりません。投入中断で ID が不明なら、重複投入を避けるため再実行前に管理者に確認してください。

## 保存と後片付け

- `HAC_EXPERIMENT` はリポジトリ名、`HAC_USER` は投入者の GitHub ユーザー名です。データは `~/.local/share/hac-lab/data/<repo>/{raw,external,processed,features}`、uv・HF キャッシュは `~/.cache/hac-lab/` で再利用します。
- 同じリポジトリから次に投入するとき、、Slurm が `COMPLETED|0:0` と記録し、かつ `outputs/` が空・未作成か、通常ファイル `outputs/.saved` がある場合だけ作業コピーを削除します。必要な成果物をすべて保存した後にだけ実験コードでマーカーを作ります。
- 作業コピーの削除から 7 日後以降の掃除で成功ログと管理用ファイルも削除します。次の投入がない場合、管理者は研究室の実行アカウントで `GITHUB_REPOSITORY_ID=<数値のリポジトリID> python3 scripts/lab-cleanup.py` を実行できます。
- 失敗・キャンセル・保存未完了・状態不明の場合は保持します。管理者は投入ログの `Run directory`（`~/.local/share/hac-lab/runs/<repository-id>/run.XXXXXXXX/`）と Slurm の終了を確認し、必要なら `repo/outputs/` を回収してから削除してください。
