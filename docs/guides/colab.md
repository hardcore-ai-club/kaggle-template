# Google Colab での実行

Linux または WSL のリポジトリルートで [Google Colab CLI](https://github.com/googlecolab/google-colab-cli)、`ssh`、`ssh-keygen` を使います。Colab Secrets の登録や Drive のマウントは不要です。

## 実行例

ローカルの `HEAD` を送るので、コードと [取得設定](../../configs/datasets.toml) は先にコミットします。push は不要です。`references/`、未追跡ファイル、未コミットの変更は送りません。

```bash
# CPU で動作確認。Kaggle や hac-core の認証情報は転送しない
uv run python scripts/colab.py experiments/261218_smoke/run.py

# 公式データと特徴量を取得して学習し、MLflow と Drive に記録
uv run python scripts/colab.py --gpu A100 --data raw,features --hac experiments/261218_baseline/run.py --track
```

2 つ目は [データの準備](setup.md#コンペ開始とデータ入手) を済ませたコンペ用の例です。スクリプトのパスは実際の実験に置き換えます。

- `--gpu` は T4 / L4 / G4 / A100 / H100 から選び、省略時は CPU です。CPU も計算資源を消費します。
- `--data all` で設定した全件、`--data raw,features` などで指定した種類だけ取得します。省略すると Kaggle へのアクセスはありません。
- `--hac` は hac-core と Drive の認証情報を VM に渡します。パスの後の `--track` は実験スクリプト側の引数です。データ取得だけなら `--hac` は不要です。

## 認証情報とランタイム

信頼できるコミットだけを実行してください。`--data` 指定時は VM 起動前に設定を確認し、手元の Kaggle CLI の OAuth セッションから有効期間 6 時間のトークンを発行します。長期の Kaggle 認証情報は転送しません。転送は使い捨て SSH 鍵と標準入力を使い、Kaggle トークンはデータ取得プロセスの環境にだけ設定します。学習には引き継ぎません。

ログと終了コードは手元で確認できます。データ取得に失敗した場合は学習を開始しません。実行に失敗した場合も VM を解放するため、未保存の出力は消えます。強制終了や通信断の後は `colab sessions` で確認し、残っていれば自分の対象だけ `colab stop -s <name>` で止めます。
