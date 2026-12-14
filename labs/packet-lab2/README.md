# 元Lab 2 — VLAN分離と復元
[校正版の元Lab 2](../../dist/practice-manual.js) に準拠。新規2960×1、PC-PT×2、PC0→Fa0/1、PC1→Fa0/2。PC0=192.168.10.10/24、PC1=192.168.10.20/24、GW空欄。意図的な同一Subnet・異VLANの負例で、一般的な本番IP設計ではない。L3機器は追加しない。

## 試験順
[SW1-base.txt](SW1-base.txt) を投入し、リンクとSTPの収束を確認する。
| ID | 操作 | 期待結果 |
|---|---|---|
| N01 | show vlan brief | VLAN10 SALES / VLAN20 DEV, Fa0/1 in 10, Fa0/2 in 20 |
| N02 | show interfaces fa0/1 switchport / fa0/2 switchport | 両ポート access、各VLAN所属が設計通り |
| N03 | show interfaces status / show spanning-tree vlan 10 / vlan 20 | 両リンクup、各access port転送可能 |
| N04 | PC0/PC1 IP Configuration | 同一 /24、異なるホストIP、GWなし |
| N05 | ARPキャッシュ初期化後 PC0→PC1 ping / Simulation | 失敗。ARP RequestはVLAN10内のみ |
| N06 | PC1→PC0 ping | 失敗 |
| C01 | Fa0/2 switchport access vlan 10; show vlan brief | 両ポートVLAN10 |
| C02 | 収束後PC0→PC1 ping / arp -a | 成功、PC1 MACへのARP解決 |
| C03 | PC1→PC0 ping / show mac address-table | 成功、両MACをVLAN10に学習 |
| R01 | Fa0/2 switchport access vlan 20; show vlan brief | 初期VLAN所属へ復元 |
| R02 | PC0→PC1 / PC1→PC0 ping | 両方向失敗（分離要件の正常結果） |
| R03 | IP設定・リンク状態・VLAN所属を再確認 | IP不変、リンク正常、分離復元 |

N05では新規PCまたは対応するARP消去を使う。ARPキャッシュが残る場合、既知MACのユニキャストでもVLAN間を越えないが、ARP Request観察の代替PASSにはしない。2台構成で受信ポート以外に転送先がないことは正常。C01: enable → configure terminal → interface fa0/2 → switchport access vlan 10 → end。R01: 同じinterfaceで switchport access vlan 20。収束後に再試験し、IP設定を変更しない。ping失敗だけでVLAN分離を証明せず、リンク・VLAN・ARPの証跡も揃える。

## 判定
初期・同一VLAN・復元を別 .pkt として保存。[session-template.json](session-template.json)をコピーし実際の出力と証跡を記入。期待されたping失敗はその試験のPASSだが、実測なしはNOT_RUN。基本構成の分離へ戻したことは復元成功であり、通信復旧を目的とする別の障害シナリオとは区別する。
静的テスト: python -m unittest discover -s labs/packet-lab2 -p "test_*.py" -v
簡略モデルはVLAN所属・転送可否・IP設計のみ検査し、ARP/STP/IOSの実行は検証しない。NETLAB実技Lab 03（元Lab 2,3,11）の一部として証跡を登録し、元Lab 2だけで全体を合格にしない。
