# kaggle-template

Hardcore AI Club の Kaggle コンペ用テンプレートです。手元の PC、研究室の GPU、Google Colab で同じ Python スクリプトと設定を使えます。

1. GitHub 上で `Use this template` → `Create a new repository` → `Private` を選び、競技用リポジトリを作成します。
2. Windows または Linux で作成したリポジトリを clone します。

[hac-core](https://github.com/hardcore-ai-club/hac-core#readme) とその前提ツール、利用するサービスの認証は設定済みとします。

[公式スキル](docs/guides/setup.md#公式スキル) の `kaggle-cli` と `colab-operator` は同梱済みです。clone 先で Codex・Claude Code・Antigravity CLI を起動すれば、スキルの個別インストールは不要です。

共通の開発方針は [AGENTS.md](AGENTS.md) にあります。Claude Code は v2.1.277 以降を使い、読み込まれない場合は `/memory` で上位ディレクトリの `CLAUDE.md` などを確認してください。

## すぐ試す

リポジトリのルートで次を実行します。uv の既定は Python 3.14 です。初回の同期にはインターネット接続が必要です。最小確認用の実験は CPU だけで動き、データや認証情報の準備は不要です。

```bash
uv sync --locked
uv run python experiments/261218_smoke/run.py
uv run python -m unittest discover -s tests
```

予測結果は `outputs/261218_smoke-*/predictions.csv` に出力されます。設定を変えて試すには `experiments/261218_smoke/config.toml` を同じ場所に `custom.toml` としてコピーし、 `seed` や `samples` を変更し、`--config` で指定します。

```bash
uv run python experiments/261218_smoke/run.py --config experiments/261218_smoke/custom.toml
```

[実験を記録](docs/guides/tracking.md)するには `--track` を付けます。MLflow への記録と Google Drive への `predictions.csv` 保存まで確認できます。

```bash
uv run python experiments/261218_smoke/run.py --track
```

## コンペデータの取得

[取得設定](configs/datasets.toml) にコンペ名や版を指定した Dataset を記入します。[Dataset の共有・取得ガイド](docs/guides/datasets.md) に沿ってローカルでは次を実行します。Colab は [起動時に取得](docs/guides/colab.md) できます。

```bash
uv run python scripts/download_data.py
```

## 実験の進め方

検証したい問い 1 つごとに `experiments/YYMMDD_short_name/` を作り、コード・設定・考察用の `README.md` をまとめます。同じ問いの `seed` や `fold` 違いは同じフォルダにまとめ、名前が重なるときは内容が分かる具体的な語を足します。

たとえば、欠損フラグが効くかを調べるなら `261218_missing_flags/` にフラグの有無を比較する実行をまとめます。翌日も同じ比較を続けるならそのまま使い、補完方法の比較に移ったら `261219_imputation/` を作ります。

フォルダ内部の構成（学習・予測・評価の分け方など）は自由です。判断に使った Run ID と考察は [実験ごとの README](experiments/261218_smoke/README.md) に残します。複数実験で共通化する処理ができたときだけ `src/competition/` を拡張します。

## 構成

| パス | 役割 |
|---|---|
| `experiments/` | 問い単位の実験フォルダ（サンプルは `experiments/261218_smoke/`） |
| `src/competition/` | 共通パッケージ（`experiment_name()` を提供。共通化したい処理ができたときだけ拡張） |
| `notebooks/` | EDA・試行錯誤用のノートブック |
| [references/](docs/guides/setup.md#参考資料の保存) | 公開 Notebook・Discussion・論文 PDF を Git で共有 |
| `scripts/` | 研究室 Slurm（`lab-submit.sh` / `lab-run.sh` / `lab-cleanup.py`）・Google Colab（`colab.py` / `colab_run.py`）用スクリプト |
| `tests/` | `unittest` テスト |
| `docs/` | 競技情報・調査メモ・利用ガイド・提出履歴 |
| `data/{raw,external,processed,features}/` | 競技・外部・前処理済みデータと特徴量キャッシュ（Git 管理外、必要時に作成） |
| `outputs/` | 学習結果・重み・OOF 予測・提出ファイルの一時出力先（Git 管理外、必要時に作成） |

## ドキュメントと関連リンク

| 分類 | 参照先 |
|---|---|
| 利用ガイド | [コンペの準備と調査](docs/guides/setup.md) / [実験記録・hac-core](docs/guides/tracking.md) / [研究室 Slurm GPU](docs/guides/lab.md) / [Google Colab](docs/guides/colab.md) |
| 競技情報 | [概要・ルール・評価指標](docs/competition/overview.md) / [データ・ライセンス](docs/competition/data.md) / [検証分割](docs/competition/validation.md) |
| 考察 | 長い分析や後から参照したい内容は [docs/research/](docs/research/) へ。短いコメントは Discord で完結 |
| 提出履歴 | [docs/submissions.md](docs/submissions.md) |
| 共通指針・基盤 | [AGENTS.md](AGENTS.md) / [hac-core README](https://github.com/hardcore-ai-club/hac-core#readme) |
