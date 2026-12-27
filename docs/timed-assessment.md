# 障害対応の定量記録

## 正本と役割
- network-lab-starter/dist: NW模擬CLI・Packet AdventureのLab 0–33を13実技Labへ対応済み・AWS統合タブ。
- learning-os/docs/ccna: Packet Adventure原典。校正済み原典の重複移植は不要。
- apps/linux-fault-lab: ローカルLinux障害実行と復旧採点の正本。
- infra-doctor: 実環境診断。訓練スコアへの変換は行わない。
- aws-cost-sentinel: FinOps製品。AWS訓練の代替ではないため変更しない。

## 指標・証拠
| 項目 | NW | Packet Tracer | Linux | AWS |
|---|---|---|---|---|
| 原因特定 | 変更前の一度の原因申告・観測/キーワード照合 | 本人申告 | 原因コード照合 | 模擬選択照合 |
| 復旧秒 | 同一コマンド再確認・疎通試験 | 全受入試験PASSの自己申告 | 提出時の実際のfixture判定 | 模擬確認 |
| ログ | CLI出力・変更イベント | 実出力貼付・申告イベント | 操作メモ・採点結果 | 模擬操作イベント |
| 保存 | 既存JSON/Markdown/ZIP | 既存JSON/Markdown/ZIP | exam.json、evidence.py | 既存AWS履歴/JSON/ZIP |

時間は開始時刻からの壁時計秒（休憩を含む）。未計測はnull/未計測表示。失敗と未実施は合格にしない。復旧は確認時の時間であり、実際のサービス回復瞬間とは異なる。ブラウザーやローカル状態ファイルは改変可能で第三者認証ではない。公開コードを見た課題は初見と主張できない。Linux操作メモは自動シェル監査ではない。実際のCLIログは秘密情報を除去した上で別途保存し、必要に応じ第三者レビューを受ける。

実績ファイル・認証情報を公開Gitへ追加しない。テストは一時ディレクトリ・ブラウザープロファイル内の合成データで行い、本人の実績件数には加えない。

## 検証
`python scripts/verify.py`、`node scripts/verify-browser.mjs`、Linux Fault Lab内で `python -m unittest discover -v`。ブラウザーはPlaywright Chromium（任意でNETLAB_CHROMIUMに実行ファイルを指定）。

## 追加の証跡保護
- AWSは4ケース。中断しても出題履歴だけを保存し、成績は未提出のまま。バックアップ取込時は観測・原因・修正・復旧イベントを再生し、採点・秒数が一致しない記録を拒否する。
- NW試験中に他の教材を開いた場合は未知評価から練習評価へ降格し、通常練習で試験ドラフトを置き換えない。
- Linux添付ログは提出時に再計算し、内容が変更された場合は再添付を要求する。これは内容整合性の確認であり本人性や第三者認証ではない。
