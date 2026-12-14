# 元Lab 3 — 802.1Q Trunk / Allowed VLAN
[校正版教材](../../dist/practice-manual.js)の元Lab 3を実測するためのキット。新規2960×2、PC-PT×4。各SW Fa0/1にVLAN10端末、Fa0/2にVLAN20端末、Gi0/1同士をAutoまたはcrossoverで接続。IPはspec.json、GWなし。SW1-base.txtとSW2-base.txtをそれぞれ投入。2960の802.1Q固定を前提にencapsulationコマンドは使わない。Native VLAN 1を両端で明示するが、許可リストは10,20のみ。VLAN1上のユーザー通信を試験する構成ではない。

## 実測試験
| ID | 操作 | 期待値 |
|---|---|---|
| N01 | 両SW show vlan brief / show interfaces status | VLAN10/20 active、各PCポートと物理リンク正常 |
| N02 | 両SW show interfaces trunk / show interfaces gi0/1 switchport | trunking、802.1Q、native 1一致、allowed 10,20 |
| N03 | 両SW show interfaces trunk / show spanning-tree vlan 10 / vlan 20 | VLAN10/20 activeかつforwarding（収束後） |
| N04 | PC0↔PC2 ping | 両方向成功 |
| N05 | PC1↔PC3 ping | 両方向成功 |
| N06 | PC0→PC1 / PC0→PC3 ping | 失敗。L3機器・GWなし |
| N07 | Simulation ModeでGi0/1を通るVLAN10/20フレームを観察 | タグ情報が表示される場合、VID10/20を確認。表示非対応ならUNSUPPORTED |
| F01 | SW2 Gi0/1 allowed vlan 10; 両SW show interfaces trunk | SW2で20除外、物理trunkは維持 |
| F02 | PC0↔PC2 ping | VLAN10通信継続 |
| F03 | PC1↔PC3 ping | VLAN20両方向失敗 |
| F04 | 両SW show vlan brief / show interfaces status | Access VLANと端末リンクに変更なし |
| R01 | SW2 Gi0/1 allowed vlan 10,20; 両SW show interfaces trunk | 元の許可リストを復元、active/forwarding確認 |
| R02 | PC0↔PC2 ping | VLAN10両方向成功 |
| R03 | PC1↔PC3 ping | VLAN20両方向成功 |
| R04 | PC0→PC1 / PC0→PC3 ping | 異VLAN通信は依然失敗 |

初回pingはARP解決とSTP収束を待ち再試験する。タグ観察はSimulation ModeのPDU詳細が対応する場合のみ行う。AccessポートのフレームとTrunk上のフレームを区別する。
障害注入: SW2で enable → configure terminal → interface gi0/1 → switchport trunk allowed vlan 10 → end。VLAN20のみ失敗、VLAN10継続を確認。復元: 同じinterfaceで switchport trunk allowed vlan 10,20。全許可に変更しない。両端のallowed、active、forwarding/not pruned欄を確認し、全正常系と分離条件を再試験する。正常・障害・復元の.pktと実出力を別保存する。

## 静的試験と証跡
python -m unittest discover -s labs/packet-lab3 -p "test_*.py" -v

簡略モデルは両端許可リスト、active/forwarding、リンク、IP/VLAN整合性の共通条件を検査する。802.1Qフレーム生成、実際のSTP収束、ARP、IOS動作やPT通信は未検証。session-template.jsonに実測のみ入力し、PASS/FAIL/UNSUPPORTED/NOT_RUNを区別。元Lab 3はNETLAB実技Lab 03の一部であり、単独で全体合格としない。
