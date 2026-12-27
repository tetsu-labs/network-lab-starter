// Downloadable training sources. Local labs need no cloud credentials.
// AWS configurations are examples for isolated accounts; never applied by NETLAB.
const local = 'terraform {\n  required_version = ">= 1.10, < 2.0"\n}\n';
const aws = local.replace('\n}', '\n  required_providers {\n    aws = {\n      source = "hashicorp/aws"\n      version = "~> 5.0"\n    }\n  }\n}') + '\nprovider "aws" {\n  region = "ap-northeast-1"\n}\n';
const vpc = `
resource "aws_vpc" "lab" {
  cidr_block = "10.42.0.0/16"
  tags = { Name = "netlab-tf-training" }
}
resource "aws_subnet" "lab" {
  vpc_id = aws_vpc.lab.id
  cidr_block = "10.42.1.0/24"
  map_public_ip_on_launch = false
}
output "subnet_id" {
  value = aws_subnet.lab.id
}
`;
const sg = `
resource "aws_security_group" "lab" {
  name_prefix = "netlab-"
  vpc_id = aws_vpc.lab.id
  description = "No inbound access"
}
variable "ami_id" {
  type = string
  description = "Confirmed AMI in your isolated account and region"
}
resource "aws_instance" "lab" {
  ami = var.ami_id
  instance_type = "t3.micro"
  subnet_id = aws_subnet.lab.id
  vpc_security_group_ids = [aws_security_group.lab.id]
  associate_public_ip_address = false
  metadata_options {
    http_tokens = "required"
  }
  root_block_device {
    encrypted = true
  }
}
`;
const bucket = `
variable "bucket_name" {
  type = string
  description = "Unique disposable lab bucket name"
}
resource "aws_s3_bucket" "lab" {
  bucket = var.bucket_name
}
resource "aws_s3_bucket_public_access_block" "lab" {
  bucket = aws_s3_bucket.lab.id
  block_public_acls = true
  block_public_policy = true
  ignore_public_acls = true
  restrict_public_buckets = true
}
data "aws_iam_policy_document" "reader" {
  statement {
    actions = ["s3:GetObject"]
    resources = ["\${aws_s3_bucket.lab.arn}/training/*"]
  }
}
resource "aws_iam_policy" "reader" {
  name_prefix = "netlab-reader-"
  policy = data.aws_iam_policy_document.reader.json
}
`;
const lab=(id,title,kind,files,steps,accept)=>({id,title,kind,files,steps,accept});
export const labs=[
 lab(1,'HCL・基本コマンド','local',{'main.tf':local+`
variable "name" {
  type = string
  default = "netlab"
}
locals {
  label = upper(var.name)
}
resource "terraform_data" "lab" {
  input = local.label
}
output "label" {
  value = terraform_data.lab.output
}
`},['専用の空ディレクトリに保存。terraform init → fmt → validate','terraform plan -out=lab.plan を確認してから terraform apply lab.plan','terraform output label → terraform plan -detailed-exitcode → terraform destroy（専用Labのみ）'],['出力 NETLAB、再planの終了コード0、destroy後state listが空']),
 lab(2,'VPC・サブネット','aws',{'main.tf':aws+vpc},['init → fmt → validate（Provider取得が必要）','専用AWSアカウント・リージョン・予算を確認し、planでVPC/CIDR/サブネットを確認','許可された検証環境でのみapplyし、コンソールまたはCLIで照合後、専用リソースをdestroy'],['10.42.0.0/16内に10.42.1.0/24、公開IP自動付与なし、終了後残存なし']),
 lab(3,'EC2・Security Group','aws',{'main.tf':aws+vpc+sg},['実際のAMI IDを確認。init → validate → plan -var="ami_id=確認したID"','EC2/EBSの費用・権限を事前確認。公開IPなし、受信許可なし、IMDSv2必須を確認','実操作は明示許可のある専用環境のみ。終了後destroy、EC2/EBS残存と料金を確認'],['EC2のサブネットとSGが一致、公開IPなし・IMDSv2、削除確認']),
 lab(4,'IAM・S3','aws',{'main.tf':aws+bucket},['ユニークな専用バケット名でplan -var="bucket_name=専用名"','アクセスブロック4項目と対象prefix限定のGetObjectを確認。ポリシーはユーザーに付与しない','許可された専用環境でのみapply、空バケットとポリシーをdestroy'],['公開アクセスブロック、training/*限定、残存なし']),
 lab(5,'変数・Module','local',{'main.tf':local+`
module "label" {
  source = "./modules/label"
  name = "network"
}
output "label" {
  value = module.label.value
}
`,'modules/label/main.tf':`
variable "name" {
  type = string
  validation {
    condition = length(var.name) > 0
    error_message = "Name must not be empty."
  }
}
resource "terraform_data" "label" {
  input = upper(var.name)
}
output "value" {
  value = terraform_data.label.output
}
`},['modules/label/main.tf を指定の階層へ保存','init → fmt -recursive → validate → plan → apply','nameを変更してplan差分を説明、再適用後destroy'],['出力 NETWORK、変数変更時の差分、後片付け']),
 lab(6,'Remote State・State Lock','aws',{'main.tf':local.replace('\n}', '\n  backend "s3" {\n    bucket = "replace-with-own-versioned-bucket"\n    key = "netlab-training/isolated.tfstate"\n    region = "ap-northeast-1"\n    use_lockfile = true\n    encrypt = true\n  }\n}')+'\nresource "terraform_data" "lab" {\n  input = "remote-state-lab"\n}\n'},['既存の専用・非公開・versioning有効バケットを所有者と確認し、名前と専用キーを差替え','init -backend=false で構文確認。本番stateを移行しない。専用環境でのみinitしplan/apply','2端末の同時書込を避け、ロックの存在・権限を観察。force-unlockや-lock=falseを通常手順にしない','専用state内リソースのみdestroy。state/バックエンドは機密扱い、バケットは無断削除しない'],['versioning/暗号化/lockfile設定、専用キー、ロック確認']),
 lab(7,'Import・構成ドリフト','aws',{'main.tf':aws+`
variable "existing_bucket_name" {
  type = string
}
resource "aws_s3_bucket" "imported" {
  bucket = var.existing_bucket_name
  lifecycle {
    prevent_destroy = true
  }
}
import {
  to = aws_s3_bucket.imported
  id = var.existing_bucket_name
}
`},['本人が作成した専用の空S3だけを対象にplan -var="existing_bucket_name=専用名"。既存業務リソース禁止','import予定と予期しない変更がないか確認。許可後のみapply','コンソールで専用バケットのタグを変更しplan -refresh-only と通常planを比較。管理対象へ戻す場合は設定を明示','所有者同意の上でimport blockを除去し、専用stateからstate rmで管理解除。実物は別手順で管理・削除'],['import予定、不要な変更なし、refresh-onlyと通常planの差、管理解除後の実物確認']),
 lab(8,'ブラインド障害対応','simulation',{},['下のブラインド試験で症状→観測→原因→修正→確認を行う','模擬の採点・原因特定秒・復旧秒と操作イベントを保存','実CLIでの再現は別途実技結果として記録する'],['原因・修正とも正解。模擬結果と実測を区別']),
 lab(9,'CI/CDと構成管理','local',{'main.tf':local+'\nresource "terraform_data" "lab" {\n  input = "validate-only"\n}\n','terraform-ci.yml':`name: Terraform checks
on: [pull_request]
permissions:
  contents: read
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: hashicorp/setup-terraform@v3
        with:
          terraform_version: "1.10.5"
      - run: terraform fmt -check -recursive
      - run: terraform init -backend=false
      - run: terraform validate
`},['空の検証用リポジトリのルートにmain.tf、CI例を .github/workflows/terraform.yml へ保存','fmtを実行してからPRを作り、validateまでのCIを確認','誤った型などを一時的に追加しCI失敗、修正して成功。applyやAWS資格情報は追加しない'],['正常PR成功・異常PR失敗・修正後成功をURLで確認']),
 lab(10,'AWSインフラ統合構築','aws',{'main.tf':aws+vpc+sg+bucket},['Lab 2–4を統合。費用・権限・AMI・bucket名を確認してplan','ネットワーク→EC2→IAM/S3の依存関係を説明、計画との差を確認','許可された専用環境だけでapply・検証・destroy。削除結果と残存費用を確認'],['VPC/EC2/SG/S3/IAMの期待状態、最小権限、後片付け'])
];
export const faults=[
 {id:'ref',topic:'HCL',symptom:'validate が未宣言参照を報告する。',observation:'resource名と参照先の識別子が一致していない。',cause:'参照名の不一致',fix:'宣言済みの正しいリソース名へ参照を修正'},
 {id:'variable',topic:'Variables',symptom:'planで入力値型のエラー。',observation:'number型に数値変換できない文字列を渡している。',cause:'変数型の不一致',fix:'変数の仕様に合う数値を入力'},
 {id:'lock',topic:'State',symptom:'別端末の実行中にstate取得が失敗。',observation:'他の正規実行が書込ロックを保持している。',cause:'有効なstateロック競合',fix:'先行実行の終了を確認してから再実行'},
 {id:'provider',topic:'Provider',symptom:'AWS planで認証できない。',observation:'選択された認証チェーンに有効な資格情報がない。',cause:'認証設定不足',fix:'許可された検証用プロファイルで認証を確認'},
 {id:'drift',topic:'Drift',symptom:'変更していないコードにplan差分が出る。',observation:'管理中の専用リソースが外部で変更された。',cause:'実環境と構成のドリフト',fix:'変更意図を確認し計画をレビューして構成または実物を整合'}
];
