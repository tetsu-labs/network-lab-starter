# 元Lab 1 — MAC Learning / ARP：実測検証キット

[校正版の元Lab 1](../../dist/practice-manual.js) に準拠。元のPC2台構成を維持し、Floodingを区別する観測用PC2を任意の追加演習に設ける。静的モデルの合格はPacket Tracer実測合格ではない。

## 基本構築
新規2960とPC-PT×2。PC0 Fa0→SW1 Fa0/1、PC1 Fa0→SW1 Fa0/2（straight-through）。Desktop > IP Configurationで192.168.1.10/24、192.168.1.20/24、GW空欄。SW1に[基本Config](SW1-base.txt)を入力しリンクとSTP収束を確認。正常版を別名保存。

## 試験仕様
| ID | 操作 | 期待結果 |
|---|---|---|
| N01 | SW1 show interfaces status / show vlan brief | Fa0/1・2 connected、VLAN1、STP forwarding（収束後） |
| N02 | ping前のPC0 arp -a / SW1 show mac address-table | 実際の初期状態を記録。空テーブルとは限らない |
| N03 | 新規PCまたは対応時ARP消去後、Simulation ModeでPC0→PC1 ping | ARP Requestは宛先FF:FF:FF:FF:FF:FF、Reply後ICMPユニキャスト |
| N04 | PC0 ping 192.168.1.20（収束・ARP後再試験） | 成功 |
| N05 | SW1 show mac address-table dynamic（未対応なら通常表示） | PC0 MAC→Fa0/1、PC1 MAC→Fa0/2、VLAN1 |
| N06 | PC0 arp -a | 192.168.1.20とPC1の実MACが対応 |
| E01 | PC2をFa0/3に追加、PC0→PC1 ping後の既知ユニキャストをSimulationで観察 | ICMP要求がSWからFa0/2のみに転送される |
| E02 | PC0のARPキャッシュを保持したままSWのdynamic MAC表をclearし、PC1宛の最初のICMP要求を観察 | ARPが再発せず宛先MAC未学習ならFa0/2・3へ未知ユニキャストFlood。条件不成立・非対応なら未実行/未対応 |
| E03 | PC1応答後のshow mac address-tableと次のICMP要求を観察 | PC1 MAC再学習後はFa0/2のみ。ARP再実行が介在した場合はE02の代替成功扱いにしない |
| F01 | SW1 Fa0/2 shutdown; show interfaces status | 管理停止・disabled |
| F02 | PC0 ping 192.168.1.20 | 失敗 |
| R01 | SW1 Fa0/2 no shutdown; STP収束を待つ | connected / forwardingに復帰 |
| R02 | PC0→PC1 ping、PC1→PC0 ping、MAC表確認 | 両方向成功、送信元MAC再学習 |

### 追加演習 E01–E03
PC2=192.168.1.30/24、GWなし。SW1 Fa0/3へ追加しVLAN1 access / no shutdown。PC0とPC1のARP・MAC学習を先に完了する。SimulationでARP/ICMPを表示。特権EXECで clear mac address-table dynamic（機種のCLI ?で対応確認）を実施し、PC0のARP表は消さず、PC1宛のICMPを直ちに発生させる。PC1 MACがSWに再学習される前の最初のフレームだけが比較対象。ARP再解決や背景通信で条件が崩れたら再試験またはNOT_RUNとする。PC2への転送とPC2による受信処理は別概念。Packet Tracerのイベント表示で転送先を確認し、対応しない機能はUNSUPPORTED。MAC表消去自体は通信障害とは限らない。

### 障害・復旧
SW1: enable → configure terminal → interface fa0/2 → shutdown → end。ping失敗とポート状態を保存。no shutdownで復元、STP収束後、両方向pingとMAC表を再取得。各段階の .pkt とログを別名で保存。

## 自動テスト
```sh
python -m unittest discover -s labs/packet-lab1 -p "test_*.py" -v
```
IP設計、Configの整合、送信元MAC学習、VLAN内Flooding、既知ユニキャスト、キャッシュの分離、非転送ポート、障害復旧を簡略モデルで検査。実際のARP、STPタイマー、MAC aging、Packet Tracer CLIの対応や通信は未検証。

## 実測記録
[session-template.json](session-template.json)をコピーし、実際の出力と証跡を入力。PASS / FAIL / UNSUPPORTED / NOT_RUNを使用。E01–E03は拡張演習として区別し、基本構成の成功とは別に記録する。自己申告記録を自動で実測PASSに変換しない。Lab 0とLab 1の証跡を既存NETLAB実技Lab 01へ紐付け、既存採点・保存形式は変更しない。
