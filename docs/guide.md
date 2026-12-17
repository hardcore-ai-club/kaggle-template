# 利用ガイド

Private リポジトリに派生し、チームで Kaggle コンペを進めるための実用ガイドです。コマンド例の `<...>` は実際の値に置き換えて使います。

## まず覚えること

1. 開始直後に公式の Overview・Evaluation・Rules を確認し、[docs/competition.md](competition.md) にそろえる
2. 比較したい実験は `hac-core` で記録し、Run ID と考察を [docs/experiments.md](experiments.md) に残す
3. 出力は run ごとのディレクトリに分け、データ・重み・認証ファイルは Git に入れない
4. 研究室 Slurm GPU や Google Colab（`--hac`）では、信頼するブランチ・コミットだけを実行し、引数やログに秘密値を出さない

初回は「コンペ開始とデータ入手」「認証管理」を読み、以降は必要な節だけを開いてください。

## コンペ開始とデータ入手

1. コンペ規約（外部データ開示ルール・期限、チームマージ期限、提出上限、最終選択数、推論時間・GPU・ネット制限、解法公開条件）と評価指標、`sample_submission.csv` の仕様を [docs/competition.md](competition.md) に記録します。
2. [Kaggle CLI](https://github.com/Kaggle/kaggle-cli)（2.2.5 で構文確認）を導入して認証します。認証は `kaggle auth login` のほか、`KAGGLE_API_TOKEN`、`~/.kaggle/access_token`、従来の `~/.kaggle/kaggle.json`（`chmod 600`）が使えます。

```bash
uv tool install -U kaggle
kaggle auth login
kaggle --version
```

3. Kaggle の Web 画面でコンペの Rules に同意したあと、公式データを `data/raw/` へ取得・展開します。`data/raw/` は読み取り専用で扱い、加工済みデータ・特徴量・モデルは再生成できる形にします。

```bash
kaggle competitions files <slug>
kaggle competitions download <slug> -p data/raw --unzip
```

4. 外部データや事前学習済み重みは、コンペの外部データ規約とライセンスを確認して [docs/competition.md](competition.md) に出典・条件を記録してから `data/external/` へ配置します。

```bash
kaggle datasets files <owner>/<dataset>
kaggle datasets download <owner>/<dataset> -p data/external/<dataset> --unzip
```

5. 早めに小さなサンプルで学習から提出形式の生成までを通し、提出パイプラインを動かせる状態にします。

## 公開 Notebook・Discussion・論文の調査

調査結果は [docs/survey.md](survey.md) に URL・参照日・Notebook 版・利用条件・仮説・検証結果（Run ID）つきで残します。取り込んだコードはライセンス・依存・外部データ・評価リークを確認し、取得した参照資料は Git 管理外の `references/` 等へ置きます。

```bash
# 公開 Notebook の検索と取得（バージョン指定可）
kaggle kernels list --competition <slug> --kernel-type notebook --sort-by voteCount --page-size 20
kaggle kernels pull <owner>/<notebook>/<version> -p references/<notebook> -m

# コンペの Discussion（numeric ID を指定）
kaggle competitions topics list <slug> --sort-by top --page-size 20
kaggle competitions topics show <slug>/<topic-id> --format json

# 特定 Notebook のトピック
kaggle kernels topics list <owner>/<notebook> --sort-by top
kaggle kernels topics show <topic-id> --format json

# 過去コンペの上位解法（Write-ups）検索
kaggle forums list
kaggle forums topics list --category competition_write_ups --search "1st place"
kaggle forums topics show <forum>/<topic-id> --format json
```

長いスレッドはページトークンを確認します。トップレベルの `kaggle discussions` は未対応、旧 `competitions topic-messages` は非推奨です。

## 検証分割・実験・提出

### 検証分割（CV）

分割単位はデータの生成過程（グループ・時系列・ID 等）に合わせます。前処理やターゲット符号化の `fit` には各 fold の学習データだけを使い、検証データからのリークを防ぎます。

共通分割を途中で変えた場合は、版番号と理由を [docs/competition.md](competition.md) と [docs/experiments.md](experiments.md) に明記し、旧分割の CV と混ぜないようにします。

### 実験管理（hac-core）

出力先は `outputs/<run名>/` のように実行単位で分けます。[実験例](../examples/smoke.py) の `experiment_name()` は `HAC_EXPERIMENT`、`origin` のリポジトリ名、作業フォルダ名の順に Experiment 名を決めます。

小容量のパラメータやメトリクスは標準 `mlflow` に記録します。モデル重みや OOF 予測などの大容量ファイル・フォルダだけ `hac.save_artifact` または `uv run hac save` で Google Drive へ保存します（サイズによる自動振り分けはありません）。

Drive の保存先は全コンペ共通の親フォルダ `mlflow` 配下の `mlflow/<Experiment 名>/<Run ID>/<SHA256>/<ファイル名またはフォルダ名>/...` です。マイドライブの共有フォルダではアップロードした人の容量を消費するため、不要な巨大チェックポイントは保存しません。

```bash
uv run hac doctor
uv run hac save <run-id> outputs/smoke-xxxx/predictions.csv   # ファイル 1 件を保存
uv run hac save <run-id> outputs/model                        # フォルダ 1 件を保存
uv run hac list <run-id>
uv run hac fetch <run-id> outputs/restored                    # 未作成・Git 管理外のパスへ全件復元
uv run hac fetch <run-id> outputs/restored_model --name model # ファイルまたはトップのフォルダ 1 件を復元
```

### 記録と提出

共有したい実験は、うまくいかなかった理由も含めて [docs/experiments.md](experiments.md) に残します。`--track` なしの試行は Run ID 列を「未記録」とし、再現コマンドと条件を書き添えます。

提出前に `sample_submission.csv` と ID・行数・列名・欠損・並び順を照合し、提出ごとに [docs/submissions.md](submissions.md) へ 1 行追記します。

## Git とテスト

- 必要なライブラリは `uv add <package>` で追加し、`pyproject.toml` と `uv.lock` を一緒にコミットします。別の環境では `uv sync --locked` で同期します。
- `main` は動く状態を保ち、`src/competition/` や検証分割・評価指標の変更は短いブランチや PR で共有します。実験試行は各自ブランチで自由に進めます。
- 引き継ぎ時はブランチまたはコミット SHA、Run ID、再現コマンドを明記します。
- 共通コードや評価・分割ロジックは `tests/` にテストを書き、`uv run python -m unittest discover -s tests` で確認します。使い捨てスクリプトすべてにテストは強制しません。

## 認証管理

要件は Python 3.11 以上、Drive 操作を使う場合は rclone 1.70.3 以上です。詳細は [hac-core README](https://github.com/hardcore-ai-club/hac-core#readme) を参照してください。

- `hac-core` は `~/.config/hac-core/.env`（Windows は `%USERPROFILE%\.config\hac-core\.env`）だけを読み込み、プロセス環境変数を優先します（カレントディレクトリの `.env` は読まれません）。Linux / macOS では `chmod 600 ~/.config/hac-core/.env` にします。
- Google Drive 用のリモートは `rclone config` で種別 `drive`、名前を既定の `gdrive` にして OAuth 認証を済ませます（別名を使う場合は `HAC_RCLONE_REMOTE` に合わせます）。Linux / macOS では `rclone.conf` も `chmod 600` にします。
- チーム共通値（`MLFLOW_TRACKING_URI`、`CF_ACCESS_CLIENT_ID`、`CF_ACCESS_CLIENT_SECRET`、`HAC_DRIVE_FOLDER_ID`）は非公開経路で配布し、公開しません。Cloudflare Access 利用時は `https://` の URI と ID・シークレットを同じ設定元にそろえます。
- 各自管理の認証（`HAC_USER`、`HAC_RCLONE_REMOTE`、Google Drive OAuth、`rclone.conf`、Kaggle 認証、Hugging Face トークン等）は共有せず、Private リポジトリであってもコード・`outputs/`・Drive・コマンド引数・ログへ出さないようにします。

## 研究室 Slurm GPU での実行

GitHub Actions の手動 `workflow_dispatch`（[Lab Slurm GPU](../.github/workflows/lab-slurm-gpu.yml)）から、固定リソース（GPU 1 / CPU 12 / RAM 32GB）の Slurm ジョブを投入します。

### 事前準備とリスク

- 管理者は Organization の Runner group で、利用を許可する `hardcore-ai-club` 内の Private リポジトリだけを選択します。Public テンプレートと fork は対象外です。各リポジトリの Settings → Secrets and variables → Actions → Variables で `LAB_RUNNER_LABEL` に研究室 Runner 固有のラベルを設定します。
- 実行アカウントに `git`・`uv`・`python3`・`rclone`・`~/.config/hac-core/.env`・実行アカウント本人の Google Drive OAuth（`rclone.conf`）を事前に用意し、データも実行前に `~/.local/share/hac-lab/data/<repo>/raw/`（必要なら `external/` 等）へ配置します。
- self-hosted runner と Slurm ジョブは研究室マシンの同一 Linux アカウント権限で動きます。そのアカウントから読めるファイル・キャッシュ・認証情報へアクセスできるため、信頼する workflow のブランチと `commit_sha` だけを実行し、`args_json` やログに秘密値を出さないでください。

### 実行・監視・キャンセル

コミット・push 後、GitHub Actions の `Lab Slurm GPU` 画面（Run workflow / Cancel workflow）または `gh` CLI から操作します。

```bash
gh workflow run lab-slurm-gpu.yml \
  -f commit_sha="$(git rev-parse HEAD)" \
  -f script=examples/smoke.py \
  -f args_json='["--track"]'

gh run list --workflow=lab-slurm-gpu.yml
gh run watch <run-id> --exit-status
gh run view <run-id> --log
```

実行を止めるときだけキャンセルを実行します。

```bash
gh run cancel <run-id>
```

### 配置・掃除条件・手動回収

- `HAC_EXPERIMENT` にはリポジトリ名、`HAC_USER` には起動した GitHub ユーザー名が入ります。データは `~/.local/share/hac-lab/data/<repo>/{raw,external,processed,features}` から `data/` 配下へリンクされ、作業コピーと `slurm.log` は `~/.local/share/hac-lab/runs/run.XXXXXXXX/`、uv・HF キャッシュは `~/.cache/hac-lab/` 配下を使います。
- 作業ディレクトリとログが自動掃除されるのは、Slurm ジョブが終了コード `0`（`COMPLETED|0:0`）で成功し、**かつ**次のどちらかを満たすときだけです。
  1. `outputs/` が存在しないか空である
  2. 保存完了後に Python が通常ファイル `outputs/.saved` を作成した
- キャンセル時は、ジョブ ID を取得済みならそのジョブ ID だけ、取得前のみジョブ名（`hac-run.XXXXXXXX`）で `scancel` します。
- 強制終了や保存失敗で片付けられなかった場合は、`~/.local/share/hac-lab/runs/run.XXXXXXXX/`（`slurm.log` と `repo/outputs/`）が残ります。`squeue` で残存ジョブがないか確認し、ログを見たうえで必要なら `repo/outputs/` の成果物を手動回収（同じ Run ID で `uv run hac save` を再実行するか退避）してから作業ディレクトリを削除します。

## Google Colab での実行

[Google Colab CLI](https://github.com/googlecolab/google-colab-cli)（0.8.1 の公式文書とソースで構文を確認、実機は未検証）と `scripts/colab.py` を使い、Linux または WSL から Colab VM 上で実行します。手元に `ssh` と `ssh-keygen` が必要です（実行ごとに使い捨て SSH 鍵を生成します）。

```bash
uv tool install -U google-colab-cli
colab sessions   # 初回認証
```

用途に合わせて実行コマンドを選びます。

```bash
# 1. CPU で hac-core 認証を送らずに試す（CPU でも計算資源を消費し、未保存出力は終了時に消える）
uv run python scripts/colab.py examples/smoke.py

# 2. GPU と --hac を付けて MLflow 記録・Drive 保存まで行う
uv run python scripts/colab.py --gpu T4 --hac examples/smoke.py --track
```

- `--gpu`（`T4` / `L4` / `G4` / `A100` / `H100`）省略時は CPU 実行、`--auth adc` は設定済み利用者向けの任意指定です。
- 内部で `colab new` / `colab ssh` / `colab stop` を使い、`HEAD` の `git archive` を送ります。アーカイブには `HEAD` で Git 追跡されているファイルすべてが含まれ、対象外になるのは未追跡ファイル（`data/`・`outputs/`・ローカル認証ファイル等）と未コミットの変更だけです。
- `--hac` 指定時だけ、チーム共通 4 変数＋`HAC_USER`（必須）＋指定 rclone の Google Drive OAuth 1 リモート分を SSH 標準入力で渡します。信頼できるコミットだけを実行し、引数やログに秘密値を出さないでください。
- ログは手元の標準出力・標準エラーに表示され、成否は終了コードで確認します（実行中の確認は `colab status -s <name>`）。
- 通常終了時は失敗しても VM を解放します。強制停止や通信断で残った場合は `colab sessions` で確認し、自分の対象だけ `colab stop -s <name>` で止めます。解放時に VM 内の未保存ファイルは失われます。

### Colab 上でのデータ準備例

データの利用許諾を確認したうえで、`--hac` 実行時の実験コードから `rclone copy` を呼び `data/raw/` へ配置する例です。

```python
import os
import subprocess
from pathlib import Path

remote = os.getenv("HAC_RCLONE_REMOTE", "gdrive")
dst = Path("data/raw")
dst.mkdir(parents=True, exist_ok=True)
subprocess.run(
    ["rclone", "copy", f"{remote}:kaggle-data/<competition>/raw", str(dst)],
    check=True,
)
```

## 困ったとき

| 症状 | 確認と対処 |
|---|---|
| `uv run hac doctor` が失敗する | `~/.config/hac-core/.env` の場所と値、rclone 1.70.3 以上、`HAC_RCLONE_REMOTE` に末尾の `:` がないか、Cloudflare Access 利用時は URI と両認証情報が同じ設定元かを確認する |
| Drive 保存が途中で失敗した | 変更していない同じファイルまたはフォルダのまま、同じ Run ID で `uv run hac save <run-id> <path>` を再実行する。別内容を保存する場合は名前か Run を分ける |
| `uv run hac fetch` が拒否される | 既存パスではなく `outputs/restored` のような未作成かつ Git 管理外のパスを指定する |
| テストが失敗する | `uv sync --locked` で依存をそろえ、`uv run python -m unittest discover -s tests` のエラー箇所を確認する |
