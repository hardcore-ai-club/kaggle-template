# コンペの準備と調査

コマンドの `<...>` は実際の値に置き換えます。

## コンペ開始とデータ入手

1. コンペ規約（外部データ開示ルール・期限、チームマージ期限、提出上限、最終選択数、推論時間・GPU・ネット制限、解法公開条件）と評価指標は [競技概要](../competition/overview.md) に、`sample_submission.csv` の仕様は [データの記録](../competition/data.md) に記入します。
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

4. 外部データや事前学習済み重みは、コンペの外部データ規約とライセンスを確認して [データの記録](../competition/data.md) に出典・条件を記録してから `data/external/` へ配置します。

```bash
kaggle datasets files <owner>/<dataset>
kaggle datasets download <owner>/<dataset> -p data/external/<dataset> --unzip
```

5. 早めに小さなサンプルで学習から提出形式の生成までを通し、提出パイプラインを動かせる状態にします。

## 公開 Notebook・Discussion・論文の調査

[調査メモ](../research/)はテーマごとに `YYMMDD_短い名前.md` を作ります。公開 Notebook は `notebooks/`、Discussion は `discussions/`、論文は `papers/`、自分たちの分析は `eda/` に置きます。たとえば `eda/261218_group_overlap.md` に、グループの重複を調べた結果と分割への影響を残します。

- 出典と条件（URL、参照日、版、ライセンス）
- 分かったことと試したい仮説
- 関連する実験フォルダへのリンク（検証した場合）

### 参考資料の保存

取得した資料はまず Git 管理外の `references/local/` に置きます。派生した Private リポジトリでは、チームで共有できる資料を次の場所にコピーしてコミットします。

| 資料 | 保存先 | 確認すること |
|---|---|---|
| 公開 Notebook | `references/notebooks/<owner>/<notebook>/v<version>/` | Kaggle の License 欄、引用元の条件、出力やコードに含まれるデータ・秘密情報 |
| 論文 PDF | `references/papers/<論文名やIDと版>/` | その版の共有条件。[arXiv のライセンス](https://info.arxiv.org/help/license/index.html) は論文ごとに確認する |

同じフォルダに著者・URL・版・ライセンス・変更内容を記した `SOURCE.md` を添えます。[Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) の場合はライセンス全文と必要な著作権表示・NOTICE を残し、出力を除いたことを Notebook 内にも明記します。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) の論文は著者名、出典、ライセンスへのリンク、変更の有無を記載します。

共有可否が不明な PDF や Discussion の全文はローカルに留め、URL と自分たちの要約を `docs/research/` で共有します。外部コードは実行前に内容・依存関係・外部データ・評価リークを確認します。

### 取得例

Discussion だけを取得する場合も、先に `references/local/` を作成してください。長いスレッドはページごとに別名で保存します。

```bash
# 公開 Notebook の検索と取得（バージョン指定可）
kaggle kernels list --competition <slug> --kernel-type notebook --sort-by voteCount --page-size 20
kaggle kernels pull <owner>/<notebook>/<version> -p references/local/<owner>/<notebook>/v<version> -m

# 共有用にコピーしたファイルからセル出力を除去（指定ファイルを上書き）
uvx nbstripout references/notebooks/<owner>/<notebook>/v<version>/<notebook>.ipynb

# コンペの Discussion（numeric ID を指定）
kaggle competitions topics list <slug> --sort-by top --page-size 20
kaggle competitions topics show <slug>/<topic-id> --format json > references/local/<topic-id>.json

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
