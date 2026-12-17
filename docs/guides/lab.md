# 研究室 Slurm GPU での実行

実験を記録する場合は [hac-core の認証設定](tracking.md) も確認してください。

GitHub Actions の手動 `workflow_dispatch`（[Lab Slurm GPU](../../.github/workflows/lab-slurm-gpu.yml)）から、固定リソース（GPU 1 / CPU 12 / RAM 32GB）の Slurm ジョブを投入します。

## 事前準備とリスク

- 管理者は Organization の Runner group で、利用を許可する `hardcore-ai-club` 内の Private リポジトリだけを選択します。Public テンプレートと fork は対象外です。各リポジトリの Settings → Secrets and variables → Actions → Variables で `LAB_RUNNER_LABEL` に研究室 Runner 固有のラベルを設定します。
- 実行アカウントに `git`・`uv`・`python3`・`rclone`・`~/.config/hac-core/.env`・実行アカウント本人の Google Drive OAuth（`rclone.conf`）を事前に用意し、データも実行前に `~/.local/share/hac-lab/data/<repo>/raw/`（必要なら `external/` 等）へ配置します。
- self-hosted runner と Slurm ジョブは研究室マシンの同一 Linux アカウント権限で動きます。そのアカウントから読めるファイル・キャッシュ・認証情報へアクセスできるため、信頼する workflow のブランチと `commit_sha` だけを実行し、`args_json` やログに秘密値を出さないでください。

## 実行・監視・キャンセル

コミット・push 後、GitHub Actions の `Lab Slurm GPU` 画面（Run workflow / Cancel workflow）または `gh` CLI から操作します。

```bash
gh workflow run lab-slurm-gpu.yml \
  -f commit_sha="$(git rev-parse HEAD)" \
  -f script=experiments/261218_smoke/run.py \
  -f args_json='["--track"]'

gh run list --workflow=lab-slurm-gpu.yml
gh run watch <run-id> --exit-status
gh run view <run-id> --log
```

実行を止めるときだけキャンセルを実行します。

```bash
gh run cancel <run-id>
```

## 配置・掃除条件・手動回収

- `HAC_EXPERIMENT` にはリポジトリ名、`HAC_USER` には起動した GitHub ユーザー名が入ります。データは `~/.local/share/hac-lab/data/<repo>/{raw,external,processed,features}` から `data/` 配下へリンクされ、作業コピーと `slurm.log` は `~/.local/share/hac-lab/runs/run.XXXXXXXX/`、uv・HF キャッシュは `~/.cache/hac-lab/` 配下を使います。
- 作業ディレクトリとログが自動掃除されるのは、Slurm ジョブが終了コード `0`（`COMPLETED|0:0`）で成功し、**かつ**次のどちらかを満たすときだけです。
  1. `outputs/` が存在しないか空である
  2. 保存完了後に Python が通常ファイル `outputs/.saved` を作成した
- キャンセル時は、ジョブ ID を取得済みならそのジョブ ID だけ、取得前のみジョブ名（`hac-run.XXXXXXXX`）で `scancel` します。
- 強制終了や保存失敗で片付けられなかった場合は、`~/.local/share/hac-lab/runs/run.XXXXXXXX/`（`slurm.log` と `repo/outputs/`）が残ります。`squeue` で残存ジョブがないか確認し、ログを見たうえで必要なら `repo/outputs/` の成果物を手動回収（同じ Run ID で `uv run hac save` を再実行するか退避）してから作業ディレクトリを削除します。
