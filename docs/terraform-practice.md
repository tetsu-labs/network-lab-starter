# Terraform実践 (NETLAB)

既存の「AWS訓練 → Terraform実践」から選択する。新規サイト・台帳は作らない。ソースは dist/terraform-data.js、既存AWS履歴へTerraform模擬・Terraform実技を区別して保存。JSON/ZIPに含む。実技は本人申告。入力ログは機密を除去し、state、バイナリplan、資格情報をコミット・添付しない。

## 実施順

| Lab | 課題 | 環境 |
|---|---|---|
| 1 | HCL・init/plan/apply/destroy | 専用ローカル |
| 2 | VPC・サブネット | 専用AWS |
| 3 | EC2・SG | 専用AWS |
| 4 | IAM・S3 | 専用AWS |
| 5 | 変数・Module | 専用ローカル |
| 6 | Remote State・S3 Lock | 専用AWS |
| 7 | Import・Drift | 専用AWS |
| 8 | ブラインド障害5種類 | ブラウザー模擬 |
| 9 | CI/CD（validateのみ） | ローカル/検証PR |
| 10 | AWS統合構築 | 専用AWS |

Terraform 1.10以降。Lab 1/5/9のterraform_dataはAWSに接続しない。各Labは空の別ディレクトリで行う。5のモジュールは画面指定の階層へ保存。9のYAMLは別の検証用リポジトリに置く場合のみ使用。AWS Provider 5.xを用いる例。初回initでProvider取得の通信が必要。実AWSは本人所有または許可された専用環境に限り、費用の見積もり・課金通知・権限・リージョン・削除対象を先に確認。applyはplanを読み、意図しない作成/変更/削除がない場合に限る。既存業務stateを利用しない。Lab 6は専用バケットを別途用意しversioning/暗号化/最小権限を確認。Lab 7は本人の専用リソースのみ、importしたリソースの無断destroyは禁止。CLIの実出力は匿名化し、テスト結果・後片付け記録を残す。

- [Terraform validate](https://developer.hashicorp.com/terraform/cli/commands/validate)
- [S3 backend](https://developer.hashicorp.com/terraform/language/backend/s3)
- [State locking](https://developer.hashicorp.com/terraform/language/state/locking)
- [terraform_data](https://developer.hashicorp.com/terraform/language/resources/terraform-data)

## 検証

`python scripts/verify.py` とブラウザー検証は合成データのみ。Terraform CLIがある環境で `node scripts/validate_terraform.mjs` を実行すると、一時ディレクトリで3ローカルLabのplan/apply/再plan/destroyを確認し、6 AWS Labはinit -backend=false とvalidateのみに制限する。AWS APIやremote state、実AWSの受入確認は行わない。問の正解とソースは公開コードにあるため、閲覧後の模擬結果を本当の初見評価にしない。
