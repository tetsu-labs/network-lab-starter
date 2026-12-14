# 元Lab 4 — STP冗長構成・収束・復元

校正版元Lab 4の三角形を再現する。2960×3、PC-PT×2、配線・IPはspec.json。新規機器を使用し、各SWのConfigを投入する。全スイッチ間ポートはVLAN1 access（単一VLAN演習）。STPは無効化しない。SW1のroot primary設定後、実際のRoot IDとpriorityを確認する。specのBID/MACとcostは等コストの説明モデル用であり、実機値を固定しない。実環境によりpriorityやcostの表示が異なる。

| ID | 操作 | 期待結果 |
|---|---|---|
| N01 | show interfaces status / show vlan brief | 全リンク正常、VLAN1 |
| N02 | 全SW show spanning-tree vlan 1 | Root IDがSW1で一致、モード・BIDを記録 |
| N03 | SW1 show spanning-tree vlan 1 | SW1の両スイッチ間ポートDesignated FWD |
| N04 | SW2/SW3 show spanning-tree vlan 1 | 等コストなら各SWのSW1直結ポートがRoot FWD |
| N05 | SW2—SW3間の両端role/state確認 | 一方Designated FWD、他方Alternate BLK/discarding。実BIDに依存 |
| N06 | PC0↔PC1 ping | 収束後両方向成功 |
| F01 | SW3の実Root Port特定、shutdown | 対象ポート管理停止。実際のポート名を記録 |
| F02 | 全SW show spanning-tree vlan 1 | 収束後、SW3はSW2経由Root Port、SW1がRootを維持 |
| F03 | PC0↔PC1 ping再試験 | 収束後両方向成功 |
| F04 | 連続pingまたは時刻付き反復試験 | 停止・復帰の実測時間を記録、固定秒数を合格条件としない |
| R01 | 遮断したポート no shutdown | 物理リンク復元 |
| R02 | 全SW show spanning-tree vlan 1 | 収束後SW1 Root、元の等コスト経路と代替ポート復元 |
| R03 | PC0↔PC1 ping | 両方向成功 |
| R04 | 全SW show interfaces status / show spanning-tree vlan 1 | 全リンク正常、ループのない転送木、意図しない設定変更なし |

正常時のRoot/Designated/Alternateを記録してから、SW3の実際のRoot Portを shutdown（等コストなら通常Gi0/2）。SW2経由へ収束後、全SWのSTP出力と双方向pingを確認。no shutdownで復元し再試験する。STPモードに応じてBLK/discardingを区別する。収束の秒数は実測し、決め打ちしない。PC側portfastは追加せず、スイッチ間ポートへも設定しない。

静的テスト: python -m unittest discover -s labs/packet-lab4 -p "test_*.py" -v

モデルは単一VLAN・等コスト三角形の定常転送木を計算する。BPDU交換、タイマー、TCN、実際のIOS/PT、複雑なSTP選出規則は未検証。MACによる代替ポート変化をテストするが、実機のBIDを記録すること。正常/障害/復元の.pktを別保存し、session-template.jsonに実測・証跡を記録。PASS/FAIL/UNSUPPORTED/NOT_RUNを区別し、元Lab 4のみでNETLAB実技Lab 04全体を合格としない。
