# OSPF 実測検証キット

**実行手順と記録支援の実装済み。Packet Tracerでの通信試験は未実施です。**

NETLABのINC-01と既存3拠点Labを、本人がPacket Tracerで検証するためのキットです。新しい訓練アプリは作りません。CLI実測・.pkt・所要時間・原因・復旧・切り戻しを記録して、NETLABの「証拠付き実績」へ転記します。

Python 3.10以上とPacket Tracerを使用します。Python標準ライブラリだけで動作します。

## 最初に実行

リポジトリのルートからWindowsのPowerShellでも実行できます。

```sh
python labs/ospf-evidence/lab.py init ospf-session
```

これで、未実施の `session.json`、正常Configのコピー、障害・復旧・切り戻し差分、証跡保存先が作成されます。既存フォルダーへの上書きは拒否します。記録フォルダーは実行者のローカルで保持してください。

## 配置・配線・IP

Packet Tracer上で2911×3、2960×3、PC×3を配置します。対象機種のIF名を `show ip interface brief` で確かめます。下記と異なる場合はConfigを合わせてください。

|接続|片側IP|相手側IP|
|---|---|---|
|R1 Gi0/1 — R2 Gi0/1|10.0.0.1/30|10.0.0.2/30|
|R2 Gi0/2 — R3 Gi0/2|10.0.0.5/30|10.0.0.6/30|
|R1 Gi0/2 — R3 Gi0/1|10.0.0.9/30|10.0.0.10/30|
|R1 Gi0/0 — SW1 — PC-HQ|192.168.10.1/24|192.168.10.10/24|
|R2 Gi0/0 — SW2 — PC-A|192.168.20.1/24|192.168.20.10/24|
|R3 Gi0/0 — SW3 — PC-B|192.168.30.1/24|192.168.30.10/24|

- LANはRouter Gi0/0 — SW Gi0/1、SW Fa0/1 — PC FastEthernet0。スイッチは既定のVLAN1を使用。
- 配線は自動選択を利用できます。PCのGatewayは各拠点の `.1`、Maskは255.255.255.0。
- 各Routerに `ospf-session/configs/baseline-*.txt` を投入します。原本のConfigは変更しません。
- [既存構成図](../../dist/original/network-lab/docs/topology.svg)、[原本の構築手順](../../dist/original/network-lab/README.md)を再利用します。
- `session.json`の版数・担当者・開始日時・終了日時を実値で記録します。日時は `2026-11-25T10:00:00+09:00` のようにタイムゾーンを含めます。

## 実施順

各段階で、下記に対応するCLI出力を `evidence/<段階>/<項目名>.txt` にUTF-8で保存し、`session.json`の対応項目の `status` と `note` を更新します。例示出力やNETLABの模擬ログを実測欄へ貼り付けないでください。対象機器名、コマンド、出力、実行日時を残します。

|段階|操作・期待する確認|保存先・試験ID|
|---|---|---|
|baseline|3台の隣接が各2件FULL。HQ→PC-A成功。PC-B→HQ拒否とACLカウンタ増加を確認|`evidence/baseline/` / `baseline.*`|
|fault|R2で `01-fault-R2.txt` を投入。R2/R3 Gi0/2のHelloを比較し、R2—R3隣接が消えるまで観測。HQ→PC-Aは維持|`evidence/fault/` / `fault.*`|
|recovery|R2で `02-recover-R2.txt` を投入。3台の隣接各2件と端末疎通を確認|`evidence/recovery/` / `recovery.*`|
|rollback|R2で `03-rollback-R2.txt` を投入。正常時の既定タイマーに戻り、隣接・通信を維持することを確認|`evidence/rollback/` / `rollback.*`|
|failover|R1で `04-failover-R1.txt` を投入。R1の隣接はR3のみ、PC-Aの経路は10.0.0.10経由。HQ起点のtracertとpingを確認|`evidence/failover/` / `failover.*`|
|final|R1で `05-final-R1.txt` を投入し、両リンク・3台の隣接各2件・通信とACL仕様を再確認|`evidence/final/` / `final.*`|

このキットでの「切り戻し」は、障害投入前の正常な既定設定へ戻すことです。障害を再投入する意味ではありません。元のConfigを保存した `.pkt` からの復元も可能です。

### コマンドとファイル名

全27項目の正確なコマンド・期待結果・ファイル名は、initで生成する `ospf-session/CHECKLIST.md` と報告書に含みます。代表例：

|試験ID|実行場所|コマンド|ログ名|
|---|---|---|---|
|baseline.neighbors-R1|R1|show ip ospf neighbor|evidence/baseline/neighbors-R1.txt|
|fault.timers-R2|R2|show ip ospf interface GigabitEthernet0/2|evidence/fault/timers-R2.txt|
|fault.timers-R3|R3|show ip ospf interface GigabitEthernet0/2|evidence/fault/timers-R3.txt|
|failover.route-R1|R1|show ip route|evidence/failover/route-R1.txt|
|failover.trace-HQ-A|PC-HQ|tracert 192.168.20.10|evidence/failover/trace-HQ-A.txt|
|final.acl-B-HQ|PC-B→R3|ping 192.168.10.10の後、R3でshow access-lists BRANCHB-IN|evidence/final/acl-B-HQ.txt|

- タイマー変更直後はNeighbor表に古い状態が残る場合があります。観測したDead intervalを基に待ち、実測の収束時間を記録します。一定秒数での復旧を保証しません。
- Ethernetの初回pingはARP解決で欠落する場合があります。初回出力を残し、再試行の4/4受信を別に記録します。
- `FULL/DR` / `FULL/BDR` / `FULL/DROTHER` など役割の表記は実環境によります。FULLのNeighbor ID集合を重視します。
- R3のACLはGi0/0の入力方向です。R3の転送ポート間を通る迂回通信まで一律遮断する仕様ではありません。
- PCでは `tracert`、ルーターでは `traceroute`。迂回の試験はPC-HQ起点です。
- 障害投入中に `write memory` を実行しません。終了後に正常性を確認して必要なら保存します。

### 撤退条件

事前確認NGなら障害投入しません。隣接・正当な端末疎通を復旧開始後5分以内に確認できない場合は、それ以上変更を重ねず `03-rollback-R2.txt` と `05-final-R1.txt` で正常状態へ戻します。正常状態を保証できなければ、保存した正常 `.pkt` を開き直し、未解決のまま記録します。正常に戻ったという本人判定を自動生成しません。

## 証跡と報告書

構成を `ospf-session/topology.pkt` として保存し、`session.json`の全項目を実際の結果に合わせて記録します。

```json
{"id": "baseline.neighbors-R1", "status": "PASS", "note": "実際に確認した隣接IDと根拠を書く"}
```

これは書式例であり実測結果ではありません。FAILはFAIL、未実施はNOT_RUNのままにします。

```sh
python labs/ospf-evidence/lab.py report ospf-session --out ospf-report
```

- `INCOMPLETE`（終了コード2）：未記録、未実施、FAIL、証跡不足、隣接ID不一致など。
- `SELF_REPORTED_COMPLETE`（終了コード0）：必須情報・ファイルがあり、本人の全判定がPASS。**第三者検証済み、実技合格、真正性保証という意味ではありません。**
- `.pkt`は非空ファイルの存在のみ確認し、内部の構成・疎通を解析しません。
- 自動解析はOSPF FULL行の限定的な抜粋チェックです。経路、ACL、ping、タイマーの意味は本人・レビュー担当がコマンドの全文と照合してください。
- `ospf-report/REPORT.md`：原因、復旧・切り戻し、所要時間、本人申告PASS数、未解決事項。
- `ospf-report/manifest.json`：証跡のSHA-256、ファイルサイズ、チェック項目。後の変更は再生成したハッシュと比較できます。署名・改ざん防止・実行証明ではありません。

NETLABの「証拠付き実績」で種別をPacket Tracer実測として、版数・.pkt名・実測CLIを登録し、REPORTの内容を原因・復旧・切り戻し欄へ転記します。添付上限を超える場合は記録フォルダーを手元に保持し、必要な証拠を選別します。本キットから個人の記録をGitHubへ自動送信しません。

## このキットのテスト

```sh
python -m unittest discover -s labs/ospf-evidence -p "test_*.py" -v
```

テスト内のCLIログと.pktバイト列は明示的な合成データです。Packet Tracerの実測や本人の達成実績に算入しません。

## NETLAB共通証跡・応募用レポートへの変換

実測作業後、既存の `session.json` と保存したCLIログをそのまま使い、共通JSONと採用担当者向けMarkdownを生成できます。

```sh
python labs/ospf-evidence/export_portfolio.py ospf-session \
  --out ospf-evidence.json \
  --markdown OSPF-PORTFOLIO.md
```

未完了のセッションでも、`INCOMPLETE` のままエクスポートします（終了コード2）。全項目が自己申告でPASSであっても、出力上は `SELF_REPORTED` とし、`LIVE_OBSERVED` や `EXTERNALLY_REVIEWED` へ自動昇格させません。生成JSONは、共有証跡CLIの `validate` や `incident_db.py import` に入力できます。診断・試験の実行や第三者の署名を伴う機能ではありません。

**注意**：エクスポートには作業内容、元データの抜粋、証跡ファイル名・ハッシュが含まれます。社内ネットワーク構成や秘密情報が混じる場合、公開前に手作業で除去してください。生成ツールは入力した実測ログの真正性を確認しません。
