# コンペの準備と調査

コマンドの `<...>` は実際の値に置き換えます。

## 公式スキル

clone したリポジトリのルートでエージェントを起動します。Codex と Antigravity CLI は `.agents/skills/`、Claude Code は `.claude/skills/` から次のスキルを読み込めます。

- [kaggle-cli](../../.agents/skills/kaggle-cli/SKILL.md) は [Kaggle 公式版](https://github.com/Kaggle/kaggle-cli/tree/f411c226afcb8864fbf9a813b21f011ffffb0d4d/skills) のコマンドガイドと参照資料です。
- [colab-operator](../../.agents/skills/colab-operator/SKILL.md) は [Google Colab 公式版](https://github.com/googlecolab/google-colab-cli/tree/8ba63ff1702dc15a7ac47bf68d187ca826f1d9b7/skills/colab-operator) のセッション操作ガイドです。

両方とも Apache License 2.0 です。更新時は両ディレクトリのスキルとライセンスを同じ版にそろえ、上の参照先も更新します。

## コンペ開始とデータ入手

1. コンペ規約（外部データ開示ルール・期限、チームマージ期限、提出上限、最終選択数、推論時間・GPU・ネット制限、解法公開条件）と評価指標は [競技概要](../competition/overview.md) に、`sample_submission.csv` の仕様は [データの記録](../competition/data.md) に記入します。
2. 各自でコンペの Rules に同意し、Private Dataset の利用者には Dataset ごとに閲覧権限を付けます。外部データや加工物の利用・共有条件は [データの記録](../competition/data.md) に残します。
3. [configs/datasets.toml](../../configs/datasets.toml) の必要な行を有効にしてコミットします。左辺は `data/` からの相対パスです。`raw` には公式コンペの slug、それ以外は `external`・`processed`・`features` の下に名前を付けて版を固定します。

```toml
raw = "competition-slug"
"processed/images-v3" = "owner/images/versions/3"
"features/embeddings-v2" = "owner/embeddings/versions/2"
```

[KaggleHub](https://github.com/Kaggle/kagglehub) で全件または必要な種類だけ取得します。Kaggle CLI の OAuth セッションを使用します。ローカルでは既存の `KAGGLE_API_TOKEN` も使えます。

```bash
uv run python scripts/download_data.py
uv run python scripts/download_data.py --only raw,features
```

同じ取得元の完了済みデータは再利用します。別の版には別の保存先を指定してください。既存ファイルは上書きしません。公式データは slug が同じなら更新を自動検出しないため、更新時は使用中のジョブがないことを確認し、旧版を退避してから再取得します。

公式データは `data/raw/` に置いて読み取り専用で扱います。早めに小さなサンプルで学習から提出形式の生成までを確認します。

## 気づきや考察のメモ

[docs/research/](../research/) 直下に、各自が大事だと思ったことを自由に書きます。ファイル名も書式も自由です。複数の資料や実験を見比べて気づいたことを、一つのメモにまとめても構いません。

たとえば `group_overlap.md` に、こんな一段落を残せます。

```md
[Discussion](../../references/discussions/123456.json) で指摘されたグループの重複が
[ベースライン](../../experiments/261218_baseline/) にもありそう。次は同じグループが
学習と検証にまたがらないように分けて、CV がどれだけ変わるか見たい。
```

## 公開 Notebook・Discussion・論文の調査

### 参考資料の保存

派生した Private リポジトリでは、チームで共有できる資料を `references/` に直接保存し、Git で管理します。

| 資料 | 保存先 | 確認すること |
|---|---|---|
| 公開 Notebook | `references/notebooks/<owner>/<notebook>/v<version>/` | Kaggle の License 欄、引用元の条件、出力やコードに含まれるデータ・秘密情報 |
| Discussion | `references/discussions/<topic-id>.json` | 本文・返信の共有条件、取得日、ページの抜け |
| 論文 PDF | `references/papers/<論文名やIDと版>/` | その版の共有条件。[arXiv のライセンス](https://info.arxiv.org/help/license/index.html) は論文ごとに確認する |

著者・URL・版・ライセンス・変更内容は関連する調査メモか資料に添える `SOURCE.md` に記録します。[Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) の場合はライセンス全文と必要な著作権表示・NOTICE を残し、出力を除いたことを Notebook 内にも明記します。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) の論文は著者名、出典、ライセンスへのリンク、変更の有無を記載します。

メンバーへの共有可否が不明な場合は、URL と自分たちの要約を `docs/research/` で共有します。外部コードは実行前に内容・依存関係・外部データ・評価リークを確認します。

### 複数件の取得

Kaggle CLI 2.2.5 では一覧と本文の取得を分けます。複数件を調べるときは、下の `list` に `--format json` を付けて候補を取得し、選んだ Notebook ごとに `pull`、Discussion ごとに `topics show` を繰り返します。`--page-size` は一覧の件数で、本文をまとめて保存する指定ではありません。

エージェントへの依頼例

> 対象コンペの投票数上位10件の公開 Notebook と上位10件の Discussion を公式 CLI で調べてください。共有できるものを下の手順で順に保存し、同じ版の Notebook はスキップしてください。取得できなかった資料は URL と理由を報告してください。ダウンロードしたコードは実行しないでください。

### 取得例

長いスレッドはページごとに別名で保存します。

```bash
# 公開 Notebook の検索と取得（バージョン指定可）
kaggle kernels list --competition <slug> --kernel-type notebook --sort-by voteCount --page-size 20
kaggle kernels pull <owner>/<notebook>/<version> -p references/notebooks/<owner>/<notebook>/v<version> -m

# 取得した Notebookからセル出力を除去（指定ファイルを上書き）
uvx nbstripout references/notebooks/<owner>/<notebook>/v<version>/<notebook>.ipynb

# コンペの Discussion（numeric ID を指定）
kaggle competitions topics list <slug> --sort-by top --page-size 20
kaggle competitions topics show <slug>/<topic-id> --format json > references/discussions/<topic-id>.json

# 特定 Notebook のトピック
kaggle kernels topics list <owner>/<notebook> --sort-by top
kaggle kernels topics show <topic-id> --format json

# 過去コンペの上位解法（Write-ups）検索
kaggle forums list
kaggle forums topics list --category competition_write_ups --search "1st place"
kaggle forums topics show <forum>/<topic-id> --format json
```

長いスレッドはページトークンを確認します。トップレベルの `kaggle discussions` は未対応、旧 `competitions topic-messages` は非推奨です。

## 検証分割（CV）

分割単位はデータの生成過程（グループ・時系列・ID 等）に合わせます。前処理やターゲット符号化の `fit` には各 fold の学習データだけを使い、検証データからのリークを防ぎます。

[検証分割](../competition/validation.md) に分割方法と変更理由を記録します。実験の README に分割版を添え、異なる版の CV は混ぜません。

## Git とテスト

- 必要なライブラリは `uv add <package>` で追加し、`pyproject.toml` と `uv.lock` を一緒にコミットします。別の環境では `uv sync --locked` で同期します。
- `main` は動く状態を保ち、`src/competition/` や検証分割・評価指標の変更は短いブランチや PR で共有します。実験試行は各自ブランチで自由に進めます。
- 引き継ぎ時はブランチまたはコミット SHA、Run ID、再現コマンドを明記します。
- 共通コードや評価・分割ロジックは `tests/` にテストを書き、`uv run python -m unittest discover -s tests` で確認します。使い捨てスクリプトすべてにテストは強制しません。
