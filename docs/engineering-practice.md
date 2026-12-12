# 技術者の実践をNETLABへ適用する

新しい訓練サイトは作らず、既存OSPFキットとmainの開発手順を強化します。公開資料から設計上の考え方を適用したもので、第三者のコードを転用したものではありません。

|参考|採用する方法|実装|
|---|---|---|
|[Network to Code: Pytest in the Networking World](https://networktocode.com/blog/pytest-in-the-networking-world/)|期待状態を明示し実測とのassertionを行う|`observations.py`で27項目を比較。標準ライブラリunittestで失敗例も検証|
|[Google SRE: Postmortem Culture](https://sre.google/workbook/postmortem-culture/)|原因・観測・判断を残し、担当と測定可能な完了条件を持つ再発防止策を追跡|仮説追記、owner/due/priority/acceptance、再試験ログを参照する本人完了状態|
|[GitHub: Continuous integration](https://docs.github.com/en/actions/get-started/continuous-integration)|変更ごとに同じ確認を自動実行|Windows/LinuxのCI、固定SHAのActions、読取権限、PR/障害テンプレート|

## 一つの障害を完了させる手順

1. Issueに症状・期待状態・再現条件・撤退条件を書く。正常Configと.pktを先に保存する。
2. `lab.py init`で作業領域を作り、CHECKLISTの正常確認を行う。仮説と採用/棄却の根拠を`hypothesis`へ追記する。
3. 既存差分で障害を投入し、CLIの全文を採取する。`record`で対象の確認項目へ保存する。失敗や不明な書式をPASSとして記録しない。
4. 復旧・切り戻し・迂回・最終確認を行う。所要時間、原因、復旧、切り戻し、ヒント数は既存session.jsonへ実値を記録する。
5. `action`へ担当・期限・優先度・完了条件を登録する。再試験ログを記録し、`close-action`で本人完了とする。レビュー担当が完了条件と試験内容の対応を確認する。
6. `report`を生成し、原因・Config・確認コマンド・未解決事項・証跡をNETLABの既存成果物へ登録する。合成データを応募実績として記載しない。

具体的なコマンドは[実測キット](../labs/ospf-evidence/README.md)参照。

## コード変更の完了条件

`python scripts/verify.py`を実行します。既存10シナリオ、34/13対応、AWS/旧記録移行・履歴・成果物・バックアップの3スイートを保ち、OSPFキットの26テストも通すことが条件です。解析しきれない実測書式はREVIEW_REQUIREDとして扱い、匿名化した再現例で対応範囲を拡張します。

CI成功はソフトウェアの回帰検証です。Packet Tracerの実行、保存ログの真正性、実務経験を証明しません。OSPFキットはCLI内で完結し、Webのブラウザー保存や記録スキーマを書き換えません。切り戻しは変更コミットのrevertで行い、個人の記録フォルダーには触れません。
