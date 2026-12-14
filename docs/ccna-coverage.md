# CCNA 出題範囲との対応・補完バックログ

確認日: 2026-12-14。現行 v1.1 を優先。v2.0 の初回試験は2027-02-03。
参照: [Cisco公式 v1.1](https://learningcontent.cisco.com/documents/marketing/exam-topics/200-301-CCNA-v1.1.pdf)、[v2.0](https://learningcontent.cisco.com/documents/marketing/exam-topics/200-301_CCNA_v2.0_Exam_Topics_PDF.pdf)、[移行告知](https://blogs.cisco.com/learning/stay-on-track-get-certified-before-the-ccna-refresh)。
対象教材: a47a738 の校正版 Lab 0–33、既存13実践Lab、10障害シナリオ。以下は教材の静的対応調査であり、試験得点・本人習熟度・実測合格ではない。対応は親項目単位。部分対応には未確認の子項目を含む。Lab番号は元教材の番号。

|v1.1項目|既存Lab|判定・不足候補|
|---|---|---|
|1.1|0,15,17,25|部分: NGFW/IPS, PoE|
|1.2|25,26,30|部分: 階層構造、spine-leaf、WAN/cloud比較|
|1.3|0,4,5|部分: 光ファイバ比較|
|1.4|0,4|部分: speed/duplex、エラー統計|
|1.5|0,6,8|部分: TCP/UDP比較|
|1.6|0,18|演習あり|
|1.7|18|部分: private範囲と公開IP|
|1.8|9|演習あり|
|1.9|9|部分: IPv6種別、EUI-64|
|1.10|0,9|部分: Windows/macOS/Linux実機|
|1.11|15,23|部分: RF、チャネル|
|1.12|24|部分: VM/container/VRF|
|1.13|1|演習あり: agingの追加確認|
|2.1|2,3,11, SUP-2.1（補完）|Voice VLAN手順追加済み、実測未検証|
|2.2|3|演習あり|
|2.3|SUP-2.3（補完）|手順追加済み: CDP/LLDP、実測未検証|
|2.4|5,26, SUP-2.4（補完）|L3 LACP手順追加済み、実測未検証|
|2.5|4,19|演習あり: 未対応保護機能は理論|
|2.6|15,23|部分: APモード|
|2.7|15,23|部分: WLC LAG|
|2.8|8,16,22|部分: 管理方式の比較|
|2.9|15,23|部分: QoS/詳細GUI|
|3.1|13,14,18|演習あり|
|3.2|13,18|部分: metricを含む経路選択|
|3.3|13,18, SUP-3.3（補完）|IPv6静的・default・host・floating手順追加済み、実測未検証|
|3.4|14,27, SUP-3.4（補完）|Broadcast/P2P・DR/BDR・障害復旧手順追加済み、実測未検証|
|3.5|20,29|参照・演習あり|
|4.1|7, SUP-4.1（補完）|static NAT・dynamic pool手順追加済み、実測未検証|
|4.2|16|部分: client/server両モード|
|4.3|0,12|演習あり|
|4.4|16|参照あり|
|4.5|16|部分: facility/severity|
|4.6|12|演習あり|
|4.7|21|理論参照あり|
|4.8|8,16|演習あり|
|4.9|—|不足候補: FTP/TFTP比較|
|5.1|22|部分: 脅威と緩和策|
|5.2|—|不足候補: 教育・物理アクセス|
|5.3|8,16|部分: console/enable/local password|
|5.4|22|部分: MFA、証明書、生体認証|
|5.5|22|部分: IPsec方式比較|
|5.6|6,8,28|部分: standard/numbered ACL|
|5.7|22, SUP-5.7（補完）|DHCP snooping/DAIの正常・障害・復旧手順追加済み、実測未検証|
|5.8|22|理論参照あり|
|5.9|15,23|部分: WPA世代比較|
|5.10|15,23|部分: WPA2 PSKのGUI操作と証跡|
|6.1|17,24|理論参照あり|
|6.2|17,24|部分: 比較ケース|
|6.3|17,24|部分: overlay/underlay/fabric・API方向|
|6.4|17,24|部分: predictive AI/ML|
|6.5|17,24|理論参照あり|
|6.6|17,24|理論参照あり|
|6.7|17,24|参照・Python例あり|

## 実装順（既存教材を変更せず補完）

1. P1: CDP/LLDP、IPv6静的経路、static/dynamic NAT、voice VLAN、L3 EtherChannel、OSPF network type、DHCP snooping/DAI。各々正常・障害・復旧・回帰確認を定義し、対応機器で未検証なら明記する。
2. P1: 実端末のIP・経路確認、物理層のエラー判定、NTP両モード、標準ACL、WPA2 GUI。
3. P2: 理論補完（表の残り）と理解度問題。Packet Tracer非対応機能は別環境または読解に分け、実測合格と混同しない。
4. v2.0追加・強化候補: OSPFv3、VRRP状態、AAA client、SFTP/SCP、DNS record診断、storm control/RA guard、Ansibleコマンド実行、AI出力の評価、packet capture、拡張ping。v1.1の達成基準を置換せず、別版として全項目の照合を行う。

## 受入条件

新規補完は既存Lab IDと保存スキーマを維持し、対応する公式項番、環境、期待値、異常系、切戻し、実測の有無を記載。採点・記録機能は既存のものを再利用。全項目対応の主張は子項目と実装状況の再調査後のみ。
