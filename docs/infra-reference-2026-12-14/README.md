# インフラ実務チートシート・L2技術面接対策
保存日: 2026-12-14
このディレクトリは学習資料のアーカイブであり、本番運用用ではない。L2実務能力の証明・採用保証ではない。

## 保存内容
- original-text/: PDF 2点の全文抽出テキスト（原本の文字化けを含む）。PDF原本ではない。
- portfolio-source/: 旧Docker対応ZIPから転記したTerraform、Bash、設定ファイル。原本の全ファイルではない。
- AUDIT.md: 精査結果、技術的修正事項、検証状況。
- portfolio-guide.md: ポートフォリオの運用・面接・検証の要点。

## 状態
旧版のTerraformにはALB、SSHキーペア、SNS通知が未実装。HTTP公開設定があるため実行前に要修正。
AWS/Docker実機実行は未確認。障害ログはサンプルであり、本人の実測証跡ではない。
このブランチでは本体のmainや既存NETLABを変更しない。旧ソースを動作確認済みとして扱わない。

## 原本（別途バイナリ登録が必要）
| ファイル | SHA-256 |
|---|---|
| infra_engineer_cheatsheet_A4.pdf | 96523aa9783967c33362cb0e6b1f38ef60cc7b9e0ff8c56a16d28957780d3f82 |
| infra_l2_interview_answers.pdf | 31993e30716fff67a6a204942fb64e0670500a7c0f2ef7f1ae1c89f3b78fd241 |
| infra_l2_evidence_repo_with_docker.zip | 36d01d43faac7997516584f1f75f7e7b2271ea505391e7ae428308b1c2c67571 |
