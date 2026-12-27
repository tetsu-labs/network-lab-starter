# 定量的・証跡付き障害訓練

## 実装範囲と重複回避
正本は network-lab-starter。Packet Adventure は 34課題/13 Lab の既存ワークベンチと詳細教材、Linux Fault Lab は apps/linux-fault-lab、AWS は dist/aws*.js に統合済み。新規アプリ・リポジトリを作らない。既存の10障害、13 Lab、AWS 9説明/12 DR 問題/18手順欄と netlab.v1 履歴を保持する。既存の採点済み記録に新しい計測値を補完しない。

| 実施場所 | 原因特定 | 復旧 | 証跡 |
|---|---|---|---|
| NETLAB 障害ラボ/ブラインド | 障害時の指定観測後、復旧前に初回仮説を確定。既存キーワード判定一致時のみ秒を計上 | 模擬受入試験の全PASSを最初に観測した時点 | 既存 commands/log/JSON/Markdown |
| Packet Tracer 13 Lab | タイマー稼働中の自己申告チェックポイント | 全PASSと実出力の記入後に自己申告。手入力時間への変更時は分離計測を破棄 | 既存ドラフト/履歴/JSON/Markdown |
| Linux Fault Lab assessment | 観測メモ後に原因分類を確定。分類一致のみ秒を付与 | submit 時の既存ローカルfixture検査がPASSの場合のみ秒を保存 | exam.json 内のイベント・採点・実行終了コード |
| AWS 模擬障害試験 | ログ・設定の模擬観測後、原因を選択して確定 | 模擬復旧操作と正常性確認 | 既存AWS履歴/JSON/Markdown。実AWS検証件数とは別 |

## Linux の利用方法
普通ユーザーで既存 assessment.py の start / next を実行。出力された試験ディレクトリを EXAM として以下を実行する。分類IDは既存の assessment.POOL と同じ。初回仮説は変更できない。

```sh
python assessment.py observe "$EXAM" "観測したコマンドと出力・根拠"
python assessment.py diagnose "$EXAM" "原因分類ID"
python assessment.py run "$EXAM" -- <コマンド> <引数>
python assessment.py operation "$EXAM" "補足した操作・結果"
python assessment.py submit "$EXAM"
python assessment.py report "$EXAM"
```

run は試験作業ディレクトリを cwd にして指定したコマンドを実行し、argv・開始/終了秒・終了コードを記録する。シェル全体の監視はしない。秘密情報を引数やメモに入れないこと。実行出力は端末に表示され、必要なものだけ自分で観測メモに転記する。run はサンドボックスではないため、試験ファイル以外を変更するコマンドは実行しないこと。

## 検証と限界
- 既存ログを読むだけでは実施証明にならない。時計、ブラウザー保存、ローカル状態は本人が操作可能。第三者試験ではない。
- 模擬NW、模擬AWS、PT自己申告、Linux fixture実行を区別する。Linux原因分類の一致は原因説明の妥当性を保証しない。PT詳細教材を読める反復ワークベンチは厳密なブラインドではない。実機・AWS APIの自動確認はしていない。
- 初回は履歴上の初回であり、他の場所での練習を検出できない。
- 未提出は実績に加えない。未確認時間は null/未記録。失敗の記録は成功件数と区別する。
- 本人の実績ではなくソフトウェアのテストのみを実施する。個人の実行記録・秘密情報はコミットしない。
