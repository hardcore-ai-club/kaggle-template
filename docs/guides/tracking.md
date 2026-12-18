# 実験の記録と成果物の共有

## 実験管理（hac-core）

リポジトリのルートで実行します。実験例ではフォルダ名が Run 名になり、実行ごとに新しい Run ID が発行されます。

```bash
uv run python experiments/261218_smoke/run.py --track
```

実験ごとに `outputs/` の下に新しいフォルダを作ります。[実験例](../../experiments/261218_smoke/run.py) では `hac.start_run(run_name=name)` が Experiment 名を自動で決め、`hac.save_artifact(path)` で予測を保存します。

研究室 GPU では、必要な成果物をすべて保存し、保存後のファイルは変更しません。未保存の出力がある作業コピーは自動回収されません。詳しくは [hac-core の実験記録と復元](https://github.com/hardcore-ai-club/hac-core/blob/main/docs/usage.md) と [研究室 GPU の自動回収](https://github.com/hardcore-ai-club/hac-core/blob/main/docs/lab.md) を参照してください。

## 考察と提出

同じ問いを検証する seed・fold・パラメータ違いは同じフォルダで扱います。個々の数値は MLflow に残し、[実験の README](../../experiments/261218_smoke/README.md) には判断に使った Run ID と結論をまとめます。失敗も次の判断に役立つものを残します。追跡しなかった場合は「未記録」とし、再現コマンドと条件を添えます。

提出前に `sample_submission.csv` と ID・行数・列名・欠損・並び順を照合し、提出ごとに [提出履歴](../submissions.md) へ 1 行追記します。
