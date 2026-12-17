# Google Colab での実行

実験を記録する場合は [hac-core の認証設定](tracking.md) も確認してください。

[Google Colab CLI](https://github.com/googlecolab/google-colab-cli)（0.8.1 の公式文書とソースで構文を確認、実機は未検証）と `scripts/colab.py` を使い、Linux または WSL から Colab VM 上で実行します。手元に `ssh` と `ssh-keygen` が必要です（実行ごとに使い捨て SSH 鍵を生成します）。

```bash
uv tool install -U google-colab-cli
colab sessions   # 初回認証
```

用途に合わせて実行コマンドを選びます。

```bash
# 1. CPU で hac-core 認証を送らずに試す（CPU でも計算資源を消費し、未保存出力は終了時に消える）
uv run python scripts/colab.py experiments/261218_smoke/run.py

# 2. GPU と --hac を付けて MLflow 記録・Drive 保存まで行う
uv run python scripts/colab.py --gpu T4 --hac experiments/261218_smoke/run.py --track
```

- `--gpu`（`T4` / `L4` / `G4` / `A100` / `H100`）省略時は CPU 実行、`--auth adc` は設定済み利用者向けの任意指定です。
- 内部で `colab new` / `colab ssh` / `colab stop` を使い、`HEAD` の `git archive` を送ります。アーカイブには `HEAD` で Git 追跡されているファイルすべてが含まれ、対象外になるのは未追跡ファイル（`data/`・`outputs/`・ローカル認証ファイル等）と未コミットの変更だけです。
- `--hac` 指定時だけ、チーム共通 4 変数＋`HAC_USER`（必須）＋指定 rclone の Google Drive OAuth 1 リモート分を SSH 標準入力で渡します。信頼できるコミットだけを実行し、引数やログに秘密値を出さないでください。
- ログは手元の標準出力・標準エラーに表示され、成否は終了コードで確認します（実行中の確認は `colab status -s <name>`）。
- 通常終了時は失敗しても VM を解放します。強制停止や通信断で残った場合は `colab sessions` で確認し、自分の対象だけ `colab stop -s <name>` で止めます。解放時に VM 内の未保存ファイルは失われます。

## Colab 上でのデータ準備例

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
