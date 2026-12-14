# 元Lab 0 — 最初の完全通信：実測検証キット
対象: NETLAB の [Packet Adventure 校正済み教材](../../dist/practice-manual.js)。基準 main 08c3842df4e3a339c58ad697a6b1251106c54f81。
静的検証と実測を分離する。Packet Tracer / IOSの実行結果はまだ一件も取得していない。

## 構築
Packet Tracerで PC-PT×1、2960×1、2911×1、Server-PT×1を新規配置。接続は [spec.json](spec.json) の links。ケーブルはPC–SW・SW–Routerはstraight-through、Router–ServerはAutoまたはcrossover。リンク安定後に実施する。
PC0 Desktop > IP Configuration: 192.168.10.10 / 255.255.255.0 / 192.168.10.1。
Server0: 192.168.20.10 / 255.255.255.0 / 192.168.20.1。
R1 CLIに [R1-base.txt](R1-base.txt) を入力。初期設定ダイアログが出た場合はno。
正常構成を lab0-normal.pkt として保存。故障・復旧・DHCP/DNSは別名で保存。実験終了後に元ファイルを残す。

## 実測順
| ID | 操作 | 期待結果 |
|---|---|---|
| N01 | R1: show ip interface brief | G0/0 と G0/1 が up/up |
| N02 | R1: show ip route | C 192.168.10.0/24 と C 192.168.20.0/24 |
| N03 | PC0: ping 192.168.10.1 | 成功 |
| N04 | PC0: ping 192.168.20.10 | 成功（初回ARP後に再試験） |
| N05 | Server0: ping 192.168.10.10 | 成功 |
| N06 | PC0: arp -a / SW1: show mac address-table / Simulation Mode | Gateway MAC、PC0の送信元MAC学習、ルータ前後のL2ヘッダとTTLを記録 |
| F01 | R1 G0/1 shutdown; show ip interface brief; show ip route | G0/1 administratively down/down、20.0/24 のConnected経路消失 |
| F02 | PC0: ping 192.168.10.1 | 成功 |
| F03 | PC0: ping 192.168.20.10 | 失敗 |
| R01 | R1 G0/1 no shutdown; show ip interface brief; show ip route | 両interface up/up、両Connected経路復帰 |
| R02 | PC0→Server0、Server0→PC0 ping | 両方向成功 |
| D01 | PC0 DHCP切替; ipconfig /all; R1 show ip dhcp binding | 192.168.10.21〜254 /24、GW .10.1、DNS .20.10、対応Binding |
| D02 | PC0 ping 192.168.20.10 / Browser http://192.168.20.10 | IP疎通とHTTP成功 |
| D03 | PC0 Browser http://lab.example.test / Simulation DNS | Aレコード192.168.20.10への解決とHTTP成功 |

F01: R1で enable → configure terminal → interface g0/1 → shutdown → end。
R01: 同じinterfaceで no shutdown → end。リンク・経路が収束してから試験。
D01の前に Server0 Services > DNS On、A record lab.example.test = 192.168.20.10 を追加しHTTP On。[R1-dhcp.txt](R1-dhcp.txt) を投入し、PC0のIP ConfigurationでDHCPへ切替。DNSやHTTPの可否はPacket Tracerの機能対応を確認。

## 静的テスト
```sh
python -m unittest discover -s labs/packet-lab0 -p "test_*.py" -v
```
IP設計、Connected経路の簡略モデル、障害/復旧の期待値、DHCP範囲、Configとの一致、未実施テンプレートを検査する。ARP・MAC・ICMP・IOS構文実行・DHCP/DNS/HTTP通信をシミュレートするものではない。

## 実測記録
[session-template.json](session-template.json) をコピーし、環境、ファイル名、各項目の実測、ログ/スクリーンショットへの相対パスを記入。PASS/FAIL/UNSUPPORTED/NOT_RUNを使う。期待値を実測欄に複製しない。PASSには実際の出力と証跡を要求する。全項目実測PASSでも自己申告の検証完了であり商用実務経験ではない。
NETLABの実技Lab 01へ証跡を紐付けるが、元Lab 0のみで統合Lab 01全体（元Lab 1を含む）をPASSにしない。
