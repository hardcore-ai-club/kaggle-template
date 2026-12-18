# Kaggle Dataset の共有と取得

チームで繰り返し使う前処理済みデータや特徴量は、作成者が Kaggle に **Private Dataset** として登録します。メンバーは Git で共有した [取得設定](../../configs/datasets.toml) から同じ版を取得します。

| 対象 | 共有方法 |
|---|---|
| 公式データ | 各自が規約に同意し、コンペから直接取得 |
| 既存の Kaggle Dataset | 元の Dataset の版を指定して取得 |
| 自作の加工データ・特徴量・共通の分割 | 再利用するものを Private Dataset に登録 |
| 実験ごとの重み・OOF | [hac-core で保存](tracking.md)。提出用 Notebook に必要なものだけ Private Dataset に登録 |

## 作成者が共有する

1. コンペ規約と元データの利用条件で加工・アップロード・チーム内共有が許可されているか確認します。出典、条件、生成コマンドや元の実験へのリンクを [データの記録](../competition/data.md) に残します。
2. Git 管理外の `outputs/upload/images/` を作り、共有するファイルだけをコピーします。ここでは前処理済み画像をまとめたファイルを例にします。認証情報、ログ、未加工の公式データを混ぜないでください。
3. 次のコマンドで [dataset-metadata.json](https://github.com/Kaggle/kaggle-cli/blob/main/docs/datasets_metadata.md) を生成します。

```bash
kaggle datasets init -p outputs/upload/images
```

`title` に内容が分かる名前、`id` に自分の Kaggle ユーザー名と Dataset の slug（例 `owner/images`）を指定します。`licenses` は元データの条件に合うものを選び、初期値のまま使えるか必ず確認します。

```bash
kaggle datasets create -p outputs/upload/images -t
```

既定は Private です。`--public` は付けません。`-t` は表形式ファイルの CSV 変換を防ぎます。サブフォルダは既定で対象外なので、必要なら事前にまとめるか `-r zip` を指定し、取得後のファイル構成を確認してください。

[Kaggle の Dataset 設定](https://www.kaggle.com/docs/datasets) で **Private** を確認し、**Settings → Sharing** から利用メンバーを招待します。研究室でも使う場合は、規約上許可された研究室の実行用 Kaggle アカウントにも閲覧権限が必要です。コンペのチーム参加だけでは権限は付きません。

## 版を固定して取得する

[configs/datasets.toml](../../configs/datasets.toml) の必要な行を有効にしてコミットします。左辺は `data/` からの相対パスです。`raw` には公式コンペの slug、それ以外は `external`・`processed`・`features` の下に名前を付けて版を固定します。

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

公式データは `data/raw/` に置いて読み取り専用で扱います。

[Colab](colab.md) は起動時に `--data raw,features` などで取得し、[研究室 GPU](lab.md) は共有ストレージに一度取得します。提出用の Kaggle Notebook では [Add Input](https://www.kaggle.com/docs/notebooks) から対象 Dataset を追加し、版と読み込み先を確認します。

## 更新する

同じ `id` のメタデータと新版に含めるファイル一式を用意し、変更理由を付けて新しい版を作ります。

```bash
kaggle datasets version -p outputs/upload/images -t -m "Resize images to 512px"
```

Kaggle で処理完了と版番号を確認します。たとえば v3 から v4 に更新したら、取得設定の該当行を `"processed/images-v4" = "owner/images/versions/4"` に変更し、実験の読み込み先と一緒にコミットします。旧版を使う実験を再現できるよう、Kaggle 上の旧版を残します。
