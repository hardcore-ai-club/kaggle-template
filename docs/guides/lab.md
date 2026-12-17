# 研究室 Slurm GPU

[Lab Submit](../../.github/workflows/lab-submit.yml) は Slurm がジョブを受理したら終了します。**Actions の成功は投入成功を意味します。** 実験の結果は [Lab Job](../../.github/workflows/lab-job.yml) で確認します。SSH や Slurm Web UI は不要です。

## 初期設定

- 管理者は Organization の Runner group で許可する Private リポジトリだけを選び、対象の Linux Runner に `lab-gpu` ラベルを設定します。両 Workflow とも Private 限定です。ラベルは実行先の指定で、アクセス制御は Runner group が担います。
- 同じ Linux アカウントとホームを使う Runner に `git`、`python3`、`uv`、Slurm CLI、[hac-core と rclone の認証](tracking.md) を用意します。公式データは事前に `~/.local/share/hac-lab/data/<repo>/raw/` へ配置します。
- 実験コードはこのアカウントの認証情報や他の実験にアクセスできます。信頼できる人とコードに限定し、引数・ログに秘密値を出さないでください。ログはリポジトリの閲覧者にも見えます。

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

## 一覧・状態・ログ・キャンセル

Actions → Lab Job で操作を選ぶか、必要なコマンドだけ実行します。同じリポジトリから投入したチーム全員のジョブが対象です。

```bash
gh workflow run lab-job.yml -f action=list
gh workflow run lab-job.yml -f action=status -f job_id=1234
gh workflow run lab-job.yml -f action=logs -f job_id=1234
```

`list` は実行中・待機中のジョブと待機理由、`status` は状態と終了後の終了コード、`logs` は末尾最大 64 KiB のうち最大 200 行を表示します。開始前にはログがなく、終了直後は会計情報の反映に時間がかかることがあります。結果は各 Actions 実行のログで確認します。

```bash
gh run list --workflow=lab-job.yml
gh run view <Actionsの実行ID> --log
```

投入中に Actions が中断された場合は、再投入の前に `list` を確認します。ジョブ ID の記録が空でも、所有者・リポジトリ ID・実行ごとのジョブ名で稼働中の 1 件に特定できれば ID を復元します。

投入後は Actions をキャンセルしても実験は止まりません。停止するときだけ次を実行し、`status` で終了を確認します。

```bash
gh workflow run lab-job.yml -f action=cancel -f job_id=1234
```

## 保存と後片付け

- `HAC_EXPERIMENT` はリポジトリ名、`HAC_USER` は投入者の GitHub ユーザー名です。データは `~/.local/share/hac-lab/data/<repo>/{raw,external,processed,features}`、uv・HF キャッシュは `~/.cache/hac-lab/` で再利用します。
- 次の投入または `list` で、Slurm が `COMPLETED|0:0` と記録し、かつ `outputs/` が空・未作成か、通常ファイル `outputs/.saved` がある場合だけ作業コピーを削除します。必要な成果物をすべて保存した後にだけ実験コードでマーカーを作ります。
- 作業コピーの削除から 7 日後以降の掃除で成功ログと管理用ファイルも削除します。コンペ終了時は最後に `list` を実行してください。
- 失敗・キャンセル・保存未完了・状態不明の場合は保持します。管理者は投入ログの `Run directory`（`~/.local/share/hac-lab/runs/<repository-id>/run.XXXXXXXX/`）と Slurm の終了を確認し、必要なら `repo/outputs/` を回収してから削除してください。
