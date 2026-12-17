# kaggle-template

Hardcore AI Club の Kaggle コンペ用テンプレートです。手元の PC、研究室の GPU、Google Colab で同じ Python スクリプトと実験設定を使えます。

1. GitHub 上で `Use this template` → `Create a new repository` → `Private` を選び、競技用リポジトリを作成します。
2. Windows または Linux に Git と [uv](https://docs.astral.sh/uv/getting-started/installation/) を用意し、競技用リポジトリを clone します。

## すぐ試す

リポジトリのルートで次のコマンドを実行します。初回の同期にはインターネット接続が必要です。実験例は CPU だけで動き、データや認証情報の準備は不要です。

```bash
uv sync --locked
uv run python examples/smoke.py
uv run python -m unittest discover -s tests
```

予測結果は `outputs/smoke-*/predictions.csv` に出力されます。設定を変えて試すには `configs/smoke.toml` を `configs/custom.toml` にコピーし、`seed` や `samples` を変更します。

```bash
uv run python examples/smoke.py --config configs/custom.toml
```

[認証設定](docs/guide.md#認証管理)を済ませたら、`uv run hac doctor` で接続を確認します。`--track` を付けて実行すると、hac-core が実験を MLflow に記録し、`predictions.csv` を Google Drive に保存します。

```bash
uv run python examples/smoke.py --track
```

## 構成

学習・予測・評価の分け方は実験ごとに決められます。複数の実験で使う処理は `src/competition/` に置きます。

| パス | 役割 |
|---|---|
| `src/competition/` | 共通パッケージ（`__init__.py` に `experiment_name()`、配下に `features/`・`models/`） |
| `configs/` | 設定ファイル（`configs/smoke.toml` など） |
| `examples/` | 動作確認サンプル（`examples/smoke.py`） |
| `notebooks/` | EDA・試行錯誤用のノートブック |
| `scripts/` | 研究室 Slurm（`lab-submit.sh` / `lab-run.sh`）・Google Colab（`colab.py` / `colab_run.py`）用スクリプト |
| `tests/` | `unittest` テスト |
| `docs/` | 利用ガイドと競技・調査・実験・提出の記録雛形 |
| `data/{raw,external,processed,features}/` | 競技・外部・前処理済みデータと特徴量キャッシュ（Git 管理外、必要時に作成） |
| `outputs/` | 学習結果・重み・OOF 予測・提出ファイルの一時出力先（Git 管理外、必要時に作成） |

## ガイドと関連リンク

コンペ開始、Kaggle CLI、認証管理、研究室 Slurm GPU・Google Colab の手順は [利用ガイド（docs/guide.md）](docs/guide.md) にまとめています。

- 記録雛形は [競技概要](docs/competition.md)、[調査メモ](docs/survey.md)、[実験記録](docs/experiments.md)、[提出履歴](docs/submissions.md) を使います。
- AI エージェント共通の作業指針は [AGENTS.md](AGENTS.md) にあります。
- 実験管理パッケージの仕様は [hac-core README](https://github.com/hardcore-ai-club/hac-core#readme) を参照してください。
