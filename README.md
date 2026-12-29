# NETLAB — ネットワーク・AWS統合訓練

Private, buildless Sites application for network-lab-starter practice. Serve dist/ as static content. No external JS dependencies.

- 10 scenario-specific incidents covering OSPF, ACL, resilient routing, VLAN, STP, DHCP and NAT.
- Scripted IOS-style CLI, strict scenario-specific Config diffs, cause keyword checks, rollback and post-rollback acceptance checks.
- Local browser storage with JSON backup/record merge. Data is not synchronized between devices.
- Blind assessment uses shuffled scenarios and marks previously started exercises as known practice.
- ZIP export separates simulated commands, self-reported Packet Tracer evidence, Config and incident reports.

Source material: original network-lab-starter.zip (7 existing files preserved under dist/original/network-lab/); Packet Adventure Lab 0–33 PDF specifications. Original .pkt absent and Packet Tracer execution unverified. Extension scenarios are adaptations, not verified simulations.

## Verification

`node --check dist/app.js`
`node verify.mjs`

Verified all 10 scenario Config/cause/record validation paths, rejected extra changes, required real-evidence metadata, ZIP CRC/UTF-8 roundtrip, and browser OSPF diagnostic/recovery/rollback/recording flow. Browser tests used preview-only data.

The source repository managed by Sites is separate from the user's GitHub network-lab-starter. No GitHub writes are performed by this application.

## Evidence portfolio extension
Preserves netlab.v1 records and the original 10-scenario trainer. Adds self-reported Packet Tracer incident entry, per-record role priority, evidence files with SHA-256, evidence and GitHub URLs, editable README/interview drafts, Markdown and ZIP exports, and a single next action. Attachments are browser-local data URLs (2MB each, 6MB per record; browser quota may be lower). JSON backup includes attachments; ZIP includes attachment JSON envelopes with original data URLs. No GitHub upload or device synchronization. Unknown assessment metrics remain separate from known practice and manual records.

## 起動と使い方

Python 3で次を実行し、http://localhost:8000 を開きます。

```sh
python -m http.server 8000 --directory dist
```

- 障害ラボ：10件の模擬障害で、症状・show出力から診断、Config復旧、切り戻し、再試験を実施します。
- Packet Tracer実践：34課題を13 Labに整理した構築・正常系検証・障害注入・復旧・Evidenceの記録機能です。
- 障害記録・証跡管理：実測と模擬を区別し、GitHub/Evidenceリンクや応募用説明を記録できます。
- 成果物出力：README・Config・Evidence・障害記録をZIPまたはMarkdownで出力します。
- 記録はブラウザー内保存です。端末間の自動同期はありません。JSONバックアップを使用してください。

元の3拠点Labの構成図・Config・構築手順は `dist/original/network-lab/` に保存しています。原本に `.pkt` は含まれていません。実機またはPacket Tracerでの実測結果は、本人の検証後に追加してください。自動テストのPASSを、ネットワーク実測や本人の課題達成実績として扱わないでください。

## 追加の検証

```sh
node --check dist/app.js
node verify.mjs
node verify-integration.mjs
```

GitHubへの初回登録には、Sites側の最新版ソース（コミット `2fb6b05`）を使用しました。34課題/13 Labの対応、取込の重複排除、既存記録と下書きの保持、不正な取込の拒否、バックアップ復元、証跡からREADME/ZIPへの出力を自動テストで確認しています。Sitesの公開設定や認証情報、利用者のブラウザー内記録はこのリポジトリに含めません。


## AWS統合版・継続更新

このリポジトリをNETLABアプリ本体の継続更新先として使用します。スレッドを整理した後も、ここからソース・更新履歴・検証手順を取得できます。

- 公開中の統合版: https://tetsu-network-fault-lab.kujomomotaro.chatgpt.site/
- AWS訓練: 同サイトの「AWS訓練」。説明9テーマ、DR比較12問、サービス別18項目。
- 共通の履歴・証跡・JSONバックアップを使用。ネットワークの34課題・13 Labと既存10障害シナリオを維持。
- 学習段階はCCNA優先を初期値にし、その後Linux・AWS・Terraformへ進めます。Linux/Terraform単独のLab集はまだありません。
- 旧AWSサイトのバックアップJSONは、AWS訓練の「旧AWS記録を取り込む」で統合。同じ試行は重複除外し、異なる既存手順は別名で保持します。

### 更新と検証

最新のmainを取得してから変更し、次の検証後にコミットしてください。

```sh
node --check dist/app.js
node --check dist/aws.js
node --check dist/aws-model.js
node verify.mjs
node verify-integration.mjs
node verify-aws.mjs
```

GitHubへのコミットとSitesへの公開は別の操作です。自動デプロイは設定していません。Sitesを更新する場合は、このリポジトリの確定したソースから公開し、反映したコミットを記録してください。今回のアプリソースはSitesコミット6793488ab0eb94055392cdc1b29c3d811c550c5bのAWS統合版に基づきます。

### データの保全

GitHubに保存するのはアプリのコード・教材・検証コードです。利用者が入力した演習履歴・添付ファイルはブラウザー内にあり、コードをアップロードしても自動保存されません。NETLABの「成果物エクスポート」からJSONバックアップを別途保存してください。認証情報・個人の実施記録・添付をソースへコミットしないでください。


## 応募管理統合版（NW Career Desk）

[apps/nw-career-desk](apps/nw-career-desk) に、NW Career DeskとApply Pilotの応募管理機能を統合したソースを保存しています。NETLABの訓練アプリとは別に起動するサーバー型アプリです。

求人・選考・応募書類・面接改善・検証成果物の紐づけ・旧記録の移行を管理します。実行・検証・データ保全の手順は同フォルダーのREADMEを参照してください。GitHubに含むのはコードで、応募記録や認証情報は含みません。


## OSPFの最初の実測検証

[labs/ospf-evidence](labs/ospf-evidence) に既存3拠点Lab用の実行キットを追加しました。正常Configを再利用し、Hello不一致の障害注入・復旧・正常設定への切り戻し・R1—R2断での迂回・最終確認を27項目で記録します。

```sh
python labs/ospf-evidence/lab.py init ospf-session
# Packet Tracerで実行し、session.jsonと実測CLI出力、topology.pktを保存
python labs/ospf-evidence/lab.py report ospf-session --out ospf-report
python -m unittest discover -s labs/ospf-evidence -p "test_*.py" -v
```

生成したCHECKLIST.mdから必要なコマンドと保存先を確認できます。未実施・FAIL・証跡不足はINCOMPLETEと判定します。全項目が揃ってもSELF_REPORTED_COMPLETE（本人申告の充足確認）であり、実測の真正性や実技合格を保証しません。実機操作を自動実行する機能や.pkt生成機能はありません。実装テスト27件は合成データで確認しており、Packet Tracer通信試験は未実施です。

この追加はGitHubの実行キットです。公開Webアプリの更新は行っていません。実測結果はNETLABの既存「証拠付き実績」へ登録できます。


## 重複整理と継続開発

[統合状況と正本](docs/netlab-integration-map.md)に、統合済み・設計のみ・別ブランチの範囲を整理しています。[開発・障害検証の手順](docs/engineering-practice.md)に従い、仮説→実測→期待値比較→復旧→再試験→再発防止を記録します。

```sh
python scripts/verify.py
```

Node.js 22とPython 3.12をCIの検証基準にします。ローカルとGitHub Actionsで同じコマンドを使用し、アプリの既存3検証スイートとOSPF記録キット27テストを確認します。CIはWindows/Linuxで実行する設定です。通信機器やAWSには接続しません。


## Evidence Folio・InfraDoctor機能統合（2026-12-12）

- Career Deskの既存成果物欄へ旧Folio取込と4形式の応募用説明を統合。原本・添付・競合版を保持し、二重入力を増やさず再利用。
- InfraDoctorをmainへ採用。ローカル診断/ログ分類のJSONをNETLABの診断ログから取り込み、既存実技記録に紐づけ。診断候補は未検証として採点から分離。
- NETLABの「Career Desk用JSON」をCareer Deskの成果物取込へ渡す。共通バックアップ・成果物ZIPにも連携用データを収録。

操作・制約は[統合状況](docs/netlab-integration-map.md)、[Folio統合詳細](docs/evidence-folio-integration.md)、[InfraDoctor](apps/infra-doctor/README.md)を参照。旧サイトは維持し、個人の記録は自動移行していません。

検証コマンドは`python scripts/verify.py`。OSPF 27件、Career Desk 10件、InfraDoctor 7件の計44テストと、既存アプリ3スイート・診断ログ連携の検証を実行します。通信機器やAWSへの実操作は含みません。

## Packet Adventure 技術校正版の統合（2026-12-14）

元Lab 0–33の校正済み詳細手順を `dist/practice-manual.js` に取り込み、実技ワークベンチの各Labから「Packet Adventure 詳細手順・校正版（元Lab）」を参照できます。34課題の対応表には理論補完（17 REST API、21 QoS、24 SDN/IaC）を追加しました。既存の13実技Lab、試験項目・ID、10模擬障害、AWS、保存形式は変更していません。理論補完は実技合格に加算しません。出典は learning-os の校正原文（コミット a0f8995f794af799c4d4327760bf886dfab2ca48）。Cisco/Packet Tracerでの実行は未検証です。`node verify-integration.mjs` に全34件の参照・表示エスケープ・旧記録維持の検証を追加。公開Sitesへのデプロイは別操作です。

## 学習機能とリリース候補

[利用マニュアル](docs/netlab-user-guide.md)・[実践カリキュラム](docs/practical-curriculum.md)・[CCNA範囲対応](docs/ccna-coverage.md)・[RC1判定基準](docs/releases/rc1-checklist.md)。ローカル起動は `python -m http.server 8000 --bind 127.0.0.1 --directory dist` を推奨。配布候補のZIPは `python scripts/package_netlab.py` で作成する。これは正式版の公開・Sitesデプロイ・実測合格を意味しない。

## Linux 実務学習ツール

| ツール | 役割 | 起動・詳細 |
|---|---|---|
| IT QUEST v2.6.6 | オフラインのIT基礎・コマンド学習 | [単体HTML](apps/it-quest/IT_QUEST_v2.6.6.html) を取得してブラウザーで開く。[開発手順](apps/it-quest/README.md) |
| Linux Fault Lab v0.10 | Ubuntu/WSL2での障害対応・復旧・採点 | [利用手順](apps/linux-fault-lab/README.md)・[統合仕様](apps/linux-fault-lab/INTEGRATION.md) |
| InfraDoctor | 実環境の診断（訓練とは区別） | [独立リポジトリ](https://github.com/tetsu-labs/infra-doctor) |

IT QUEST と Linux Fault Lab の今後の開発先は、このリポジトリの `main` の各アプリディレクトリです。旧 `infra-doctor-v01` および `linux-fault-lab-v010` ブランチは既存履歴保護のため残します。NETLAB 本体は従来どおり `dist/` です。

IT QUEST はブラウザー内の学習補助で、Linux Fault Lab の WSL2/Docker 実機検証は別途必要です。訓練結果を実務実績とはみなしません。


## 定量障害訓練（2026-12-27）

既存のNETLAB、Packet Adventure、Linux Fault Lab、AWS訓練の履歴を再利用する。別アプリ・別台帳は作らない。

- NETLAB: ブラインド評価で変更前に原因を一度確定し、模擬Config適用後の同一観測コマンドと疎通確認で復旧秒を記録。未確定は未計測。総所要時間とは別。既存の切り戻し・全受入確認を維持。
- Packet Adventure: 13 Labのワークベンチで症状を記録後「障害対応計測開始」→原因の申告→復旧の申告。全必須試験の出力と自己判定PASSが復旧申告に必要。自己申告であり、Packet Tracerへの直接接続・実機自動採点ではない。未知障害は従来どおり第三者が仕込む。
- Linux: 既存の10件試験に診断コード申告・操作メモ・実ファイル等の復旧判定時刻を追加。従来の復旧合格と原因も正しい定量合格を分ける。
- AWS: 既存AWSタブの「ブラインド障害」で4件の模擬障害をランダム出題。観測→原因確定→修正選択→確認を採点。履歴上未出題と復習を区別する。AWS APIは使用せず、クラウド実測に数えない。

詳細は [計測・証跡の扱い](docs/timed-assessment.md)。ソフトウェアテストの合格は本人の訓練実績に登録しない。既存の保存データを遡及して補完しない。

## Terraform実践（NETLAB AWS訓練に統合）

既存AWS訓練の「Terraform実践」から10 Lab（ローカル3、AWS専用環境6、模擬1）を利用できます。HCLファイルをダウンロードし、実行は専用端末で行います。5種類のブラインド障害模擬は既存採点・時間・ログ・バックアップを再利用し、自己申告のCLI実技と区別します。実技記録は受入結果と切り戻し・削除確認を記入して保存します。AWSの説明・DR・NWの成績に合算しません。構文検証だけでは実技合格にできません。

[Terraform実践手順](docs/terraform-practice.md)。`node verify-terraform.mjs` は合成記録の回帰検証。`node scripts/validate_terraform.mjs` はTerraform CLIでローカル3課題のライフサイクルとAWS課題の構文・Providerスキーマを確認します。AWS APIへの接続、課金リソースの作成、Remote State操作は自動検証に含めません。

### 共通検証エンジン

既存のLinux実状態採点、AWS/Terraform模擬採点、Packet Tracer・IT QUEST・NETLABの記録を読み取り専用で接続する初期版。自己申告と実状態観測は別分類。第三者による再計算と外部保管ハッシュの照合については [共通検証仕様](docs/common-verification.md) を参照。
