# Kaggle Dataset の共有と取得

公式データは各自でコンペ規約に同意して取得し、`data/raw/` は読み取り専用で扱います。既存の Dataset は元の版を指定します。

## 自作データを共有する

再利用する特徴量や分割は、コンペ規約と元データの条件が **Group 全員への共有** を認めている場合に限り、Private Dataset にします。[データの記録](../competition/data.md) に出典・利用条件・生成手順を残してください。

[アップロードするファイルとメタデータの準備](https://github.com/hardcore-ai-club/hac-core/blob/main/docs/datasets.md) を済ませてから実行します。作成後、hac-core が Kaggle Group `hardcore-ai-club` に閲覧権限を付けます。

```bash
uv run hac dataset upload outputs/upload/images
```

## 同じ版を取得する

Kaggle で版番号を確認し、[configs/datasets.toml](../../configs/datasets.toml) に取得元と配置先を記入します。新版では配置先も変え、実験コードと一緒にコミットします。

```toml
raw = "competition-slug"
"processed/images-v3" = "owner/images/versions/3"
```

```bash
uv run hac dataset download --only raw,processed
```

Colab では `--data raw,processed`、研究室 GPU では Lab Submit の `script=@dataset` と `args_json=["--only","raw,processed"]` を使います。提出用 Notebook では Add Input で同じ版を選び、読み込み先を確認します。
