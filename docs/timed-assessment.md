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

## 統合・公開確認（2026-12-27、日本時間）

- [PR #41](https://github.com/tetsu-labs/network-lab-starter/pull/41) を基準に、未反映の証跡保護だけを [PR #42](https://github.com/tetsu-labs/network-lab-starter/pull/42) で統合。競合した旧PR #40は重複を避けて閉じた。
- 確定main: [5a6deb028cca263cfc77d76ea0d2280515ec9f9d](https://github.com/tetsu-labs/network-lab-starter/commit/5a6deb028cca263cfc77d76ea0d2280515ec9f9d)。PRのCIは11成功・1スキップ（公開処理）、mainのCIは7成功。Linux Fault Labの28テスト成功。いずれもソフトウェア検証。
- [GitHub Pages公開ジョブ](https://github.com/tetsu-labs/network-lab-starter/actions/runs/52051096378/job/160942146179) は成功。
- [既存NETLAB](https://tetsu-network-fault-lab.kujomomotaro.chatgpt.site) はSites版6へ反映済み（Sitesソース `19126a575b0c9e2f4c36ea440325828c9ebe857f`、公開処理成功）。公開用distの37ファイルは上記mainのGit blob SHAと全件一致。既存アクセス範囲を維持した。
- 未実施: 本人のPacket Tracer実操作、自宅WSL2上での復旧、AWS実環境の障害復旧。本検証から本人の成績は生成していない。

次の行動は機能追加ではなく、既存の初見障害試験を本人が実施し、原因特定・復旧時間と検証ログを蓄積すること。応募時は対象環境・難易度・支援の有無を添えて説明する。外部OSSレビューを含む独立した技術貢献の方針は [統合状況の既存目標](netlab-integration-map.md#外部技術実績の今後の目標2026-12-12) を参照し、別台帳は作らない。
