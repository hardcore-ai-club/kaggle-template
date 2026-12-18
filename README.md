# kaggle-template

Hardcore AI Club の Kaggle コンペ用テンプレートです。ローカル、研究室 GPU、Google Colab で同じコードと設定を使えます。

## はじめる

GitHub の **Use this template** からコンペ用の **Private** リポジトリを作成し、clone します。[hac-core](https://github.com/hardcore-ai-club/hac-core#readme) と各サービスの認証は設定済みとします。

リポジトリのルートで、疑似データを使った CPU 実験とテストを実行します。

```bash
uv sync --locked
uv run python experiments/261218_smoke/run.py
uv run python -m unittest discover -s tests
```

実験は検証したい問いごとに `experiments/YYMMDD_short_name/` を作り、[実験例](experiments/261218_smoke/) のようにコード・設定・考察をまとめます。

## ガイド

- [コンペの準備と調査](docs/guides/setup.md) · [Dataset の共有と取得](docs/guides/datasets.md)
- [研究室 GPU](https://github.com/hardcore-ai-club/hac-core/blob/main/docs/lab.md) · [Google Colab](https://github.com/hardcore-ai-club/hac-core/blob/main/docs/colab.md)
- [実験記録と成果物の共有](docs/guides/tracking.md) · [提出履歴](docs/submissions.md)
