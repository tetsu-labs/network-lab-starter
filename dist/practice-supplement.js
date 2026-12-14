// Supplemental reference only: does not change the 34/13 plan or scores.
export const discoveryLab = Object.freeze({
  id: 'SUP-2.3', objective: 'CCNA v1.1 2.3', title: 'CDP / LLDP 隣接機器の発見',
  sections: Object.freeze([
    ['構成・前提', '新規2960を2台（SW1/SW2）、PCを2台配置。SW1 Gi0/1–SW2 Gi0/1、各PCをFa0/1に接続。既定VLAN1、PC1=192.168.1.10/24、PC2=192.168.1.20/24、GW不要。各SWでhostnameを設定し、リンク安定後にPC間pingを確認。正常.pktを別保存する。'],
    ['正常系 CDP', '両SWの特権EXECから configure terminal → cdp run → interface g0/1 → cdp enable → end。show cdp neighbors / show cdp neighbors detail。対向名、local interface、port ID、holdtimeを記録する。管理IPの表示は必須ではない。'],
    ['正常系 LLDP', '両SWで configure terminal → lldp run → interface g0/1 → lldp transmit → lldp receive → end。show lldp neighbors / show lldp neighbors detail。対向のSystem Name（広告される場合）、Chassis ID、Port IDを照合。機種・PT版でコマンド非対応なら未対応と記録する。'],
    ['障害A CDP', 'SW1 Gi0/1で no cdp enable。SW1/SW2の隣接表を確認し、既存エントリのholdtime満了を待つ。CDP隣接が消えてもPC間pingと物理リンクが正常であることを確認。LLDPが有効ならその隣接は維持される。'],
    ['復旧A', 'SW1 Gi0/1で cdp enable。新しい広告を待ち、両側CDP隣接とpingを再確認。'],
    ['障害B LLDP方向', '両側LLDP正常を確認後、SW1 Gi0/1で no lldp transmit。SW2からSW1の広告が消えるまで待つ。SW1のreceiveは維持しているため、SW1側のSW2隣接は維持されることを期待。CDPとpingも再確認。'],
    ['復旧B・切戻し', 'SW1 Gi0/1で lldp transmit。両側のLLDP/CDP隣接とpingを再確認。初期状態と異なる設定を残さない場合は事前のrunning-configまたは正常.pktへ戻す。未知の本番機器で発見プロトコルを無断で有効化しない。'],
    ['合格条件と証跡', '正常・障害A/B・復旧後の各show出力、ping、設定差分、実測holdtime、原因を記録。未対応はPASSにしない。既存Lab01の記録欄または別の補完証跡として管理し、13 Labの必須試験数や未知障害スコアには加算しない。']
  ].map(Object.freeze))
});
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function discoveryHtml(){
  return '<section class="subcard"><h3>'+escape(discoveryLab.id+' · '+discoveryLab.title)+'</h3><p class="muted">補完教材 / CCNA v1.1 2.3 / 実機・Packet Tracer未検証 / 採点対象外</p>'+discoveryLab.sections.map(([title,body])=>'<details><summary>'+escape(title)+'</summary><p>'+escape(body)+'</p></details>').join('')+'</section>';
}

export const ipv6StaticLab = Object.freeze({
  id: 'SUP-3.3', objective: 'CCNA v1.1 3.3', title: 'IPv6 静的・デフォルト・ホスト・Floating Static Route',
  sections: Object.freeze([
    ['構成・前提', '新規2911を2台、PCを2台使用。PC-A–R1 G0/0、R1 G0/1–R2 G0/0（主回線）、R1 G0/2–R2 G0/2（予備回線）、R2 G0/1–PC-B。PC-A=2001:db8:10::10/64 GW 2001:db8:10::1、PC-B=2001:db8:20::10/64 GW 2001:db8:20::1。PTのIPv6設定画面に入力。IPv6 routing対応を確認。'],
    ['R1 初期設定', 'enable\nconfigure terminal\nhostname R1\nipv6 unicast-routing\ninterface g0/0\n ipv6 address 2001:db8:10::1/64\n no shutdown\nexit\ninterface g0/1\n ipv6 address 2001:db8:12::1/64\n no shutdown\nexit\ninterface g0/2\n ipv6 address 2001:db8:13::1/64\n no shutdown\nexit\nend'],
    ['R2 初期設定', 'enable\nconfigure terminal\nhostname R2\nipv6 unicast-routing\ninterface g0/0\n ipv6 address 2001:db8:12::2/64\n no shutdown\nexit\ninterface g0/1\n ipv6 address 2001:db8:20::1/64\n no shutdown\nexit\ninterface g0/2\n ipv6 address 2001:db8:13::2/64\n no shutdown\nexit\nend'],
    ['正常系：静的経路', '各PCから自LANのGW、各Routerから直接接続対向へのpingを確認。R1で ipv6 route 2001:db8:20::/64 g0/1 2001:db8:12::2、R2で ipv6 route 2001:db8:10::/64 g0/0 2001:db8:12::1 をglobal configで投入。end後 show ipv6 interface brief / show ipv6 route / show ipv6 neighbors。双方のPC間ping成功と静的経路Sを確認。正常.pktを別保存する。'],
    ['障害A：復路欠落', 'R2で no ipv6 route 2001:db8:10::/64 g0/0 2001:db8:12::1。PC-A→PC-Bのping失敗を期待。R1の往路が残っていても往復疎通は成立しない。R2の経路表を確認し元のipv6 routeを再投入。両方向のpingを再試験。'],
    ['デフォルト・ホスト経路', 'R1でLAN-Bへの個別経路を削除し ipv6 route ::/0 g0/1 2001:db8:12::2 を投入。R2の復路は維持。経路表とpingで確認。続いて ipv6 route 2001:db8:20::10/128 g0/2 2001:db8:13::2 を追加し、宛先PC-Bへの最長一致と選択経路を確認する。必要ならR2側の返り経路が異なることも記録する。/128と::/0を正確なnoコマンドで削除し、元の/64を復元する。'],
    ['障害B：Floating Static', '正常な主回線/64経路を維持した状態でR1に ipv6 route 2001:db8:20::/64 g0/2 2001:db8:13::2 200、R2に ipv6 route 2001:db8:10::/64 g0/2 2001:db8:13::1 200 を追加。主経路のADは通常1。R1 G0/1をshutdownし、両端で主経路消失・予備経路選択を確認。PC間pingとtracert（PT対応時）を再実施。片端だけリンク状態が変わらない場合は両端の状態を確認し、未解決なら記録する。'],
    ['復旧・切戻し', 'R1 G0/1をno shutdownし、主経路への復帰と両方向疎通を確認。予備経路を元の状態へ戻す必要があれば、追加したAD200の2行だけをnoで削除。必要なら正常.pktから復元する。リンクupのままの遠隔障害はFloating Staticだけでは検出できない場合がある。'],
    ['証跡と判定', '初期・正常・障害A・復旧A・デフォルト/ホスト・障害B・復旧Bの経路表、インターフェース状態、両方向ping、変更差分、原因・切戻し結果を保存。未対応・未測定はPASSにしない。既存13 Labの採点や未知障害成績には加算しない。']
  ].map(Object.freeze))
});
export function ipv6StaticHtml(){
  return '<section class="subcard"><h3>'+escape(ipv6StaticLab.id+' · '+ipv6StaticLab.title)+'</h3><p class="muted">補完教材 / CCNA v1.1 3.3 / 実機・Packet Tracer未検証 / 採点対象外</p>'+ipv6StaticLab.sections.map(([title,body])=>'<details><summary>'+escape(title)+'</summary><pre>'+escape(body)+'</pre></details>').join('')+'</section>';
}

export const natLab = Object.freeze({
 id:'SUP-4.1', objective:'CCNA v1.1 4.1', title:'Static NAT / Dynamic NAT pool',
 sections:Object.freeze([
 ['構成・前提','PC-AとPC-Bを2960経由でR1 G0/0へ接続。PC-A=192.168.10.10/24、PC-B=.11/24、GW=.1。R1 G0/1をR2 G0/0へ接続。R1 G0/1=198.51.100.1/24、R2 G0/0=198.51.100.2/24。R2 G0/1=203.0.113.1/24、Server=203.0.113.10/24 GW=203.0.113.1。文書用アドレスを隔離ラボで使用。ServerのHTTPを有効化する。'],
 ['R1 基本設定','enable\nconfigure terminal\ninterface g0/0\n ip address 192.168.10.1 255.255.255.0\n ip nat inside\n no shutdown\nexit\ninterface g0/1\n ip address 198.51.100.1 255.255.255.0\n ip nat outside\n no shutdown\nexit\nip route 203.0.113.0 255.255.255.0 198.51.100.2\nend'],
 ['R2 基本設定','enable\nconfigure terminal\ninterface g0/0\n ip address 198.51.100.2 255.255.255.0\n no shutdown\nexit\ninterface g0/1\n ip address 203.0.113.1 255.255.255.0\n no shutdown\nexit\nend\nR2に192.168.10.0/24への経路やdefault routeを設定しない。R1からServerへの到達性、PCからGWへの到達性を先に確認。'],
 ['Static NAT','R1 global config: ip nat inside source static 192.168.10.10 198.51.100.10。PC-AからServerへHTTPとping。show ip nat translations / show ip nat statistics でinside localとinside globalを照合。Serverから198.51.100.10へのpingも確認（PCのICMP応答やPT対応に依存）。PC-Bには変換を設定していない。正常状態を別名保存。'],
 ['障害A・復旧','R1 G0/1で no ip nat outside。新規通信の変換と疎通を確認し、show running-configで適用方向を特定。ip nat outsideで復元し再試験。既存変換の影響は記録し、必要なら隔離ラボ内で動的変換を消去する。'],
 ['Dynamic NAT','Static設定を no ip nat inside source static 192.168.10.10 198.51.100.10 で除去。R1 global config:\naccess-list 10 permit 192.168.10.0 0.0.0.255\nip nat pool LABPOOL 198.51.100.20 198.51.100.21 netmask 255.255.255.0\nip nat inside source list 10 pool LABPOOL\nend\nPC-A/BからHTTPを発生させ、別々のinside globalアドレスと変換表を確認。overloadを指定しない。'],
 ['障害B・プール枯渇','第3のPC-C=192.168.10.12/24 GW=.1を追加。先の2台の有効な動的変換を保持した状態で新規HTTP通信を試みる。2個のアドレスが使用中なら新規変換が割り当てられないことを期待。タイムアウト・実装差を記録し、失敗を再現できなければ未確認とする。隔離ラボ限定で clear ip nat translation * を実行しPC-Cを再試験する。'],
 ['切戻し・証跡','通信を停止し、隔離ラボ内で動的変換を消去した後、no ip nat inside source list 10 pool LABPOOL、no ip nat pool LABPOOL、no access-list 10 の順で今回の専用設定を除去。正常.pktから復元も可。正常・故障・復旧時のHTTP/ping、変換表、統計、Config差分を保存。PT未対応はPASSにしない。既存13 Labと未知障害の採点には加算しない。']
 ].map(Object.freeze))
});
export function natHtml(){
 return '<section class="subcard"><h3>'+escape(natLab.id+' · '+natLab.title)+'</h3><p class="muted">補完教材 / CCNA v1.1 4.1 / 実機・Packet Tracer未検証 / 採点対象外</p>'+natLab.sections.map(([title,body])=>'<details><summary>'+escape(title)+'</summary><pre>'+escape(body)+'</pre></details>').join('')+'</section>';
}

export const voiceVlanLab = Object.freeze({"id":"SUP-2.1","objective":"CCNA v1.1 2.1","title":"Voice VLAN・Data VLAN","sections":[["構成","隔離ラボで2960（PoE対応機種または電話用電源）、IP Phone、PC-A、PC-Bを使用。SW Fa0/1→電話のSwitchポート、電話PCポート→PC-A、SW Fa0/2→PC-B。PC-A/Bは192.168.10.10/24と192.168.10.20/24、GW不要。電話のIP取得・通話は別途DHCP/CME等が必要で、本演習の必須条件ではない。"],["正常設定","enable\nconfigure terminal\nvlan 10\n name DATA\nexit\nvlan 20\n name VOICE\nexit\ninterface fa0/1\n switchport mode access\n switchport access vlan 10\n switchport voice vlan 20\n spanning-tree portfast\nexit\ninterface fa0/2\n switchport mode access\n switchport access vlan 10\n spanning-tree portfast\nexit\nend"],["正常試験","show interfaces fa0/1 switchport / show vlan brief / show mac address-table / show cdp neighbors。Access VLAN 10とVoice VLAN 20を確認。PC間pingを実施。電話から音声VLANのフレームが実際に発生する環境ではタグまたはMAC学習も確認する。設定表示だけで音声通信成功としない。正常.pktを別保存。"],["障害・復旧","Fa0/1で no switchport voice vlan。show interfaces fa0/1 switchport でVoice VLAN割当の消失を確認し、Data VLAN設定が維持されることを確認。電話の状態変化は実装依存のため実測を記録。switchport voice vlan 20 で復元。PC間pingと設定表示を再試験。"],["証跡・切戻し","変更前後のshow出力、PC疎通、電話の実際の状態、差分を保存。電話経由通信・タグ観測が未対応の場合は未確認と明記。正常.pktに戻せるよう保持する。既存13 Labの採点対象外。"]]});
export function voiceVlanHtml(){return '<section class="subcard"><h3>'+escape(voiceVlanLab.id+' · '+voiceVlanLab.title)+'</h3><p class="muted">補完教材 / CCNA v1.1 2.1 / 実機・Packet Tracer未検証 / 採点対象外</p>'+voiceVlanLab.sections.map(([title,body])=>'<details><summary>'+escape(title)+'</summary><pre>'+escape(body)+'</pre></details>').join('')+'</section>';}
export const l3ChannelLab = Object.freeze({"id":"SUP-2.4","objective":"CCNA v1.1 2.4","title":"L3 EtherChannel・LACP","sections":[["構成","新規L3スイッチ2台（例3560、routed port/LACP対応を要確認）。両SWのGi0/1同士、Gi0/2同士を直接接続。PC-A/Bを各SW Fa0/1へ接続。PC-A=192.168.10.10/24 GW 192.168.10.1、PC-B=192.168.20.10/24 GW 192.168.20.1。非対応の機種は未実行とする。"],["SW1設定","enable\nconfigure terminal\nip routing\ninterface range g0/1 - 2\n no switchport\n no ip address\n channel-group 1 mode active\n no shutdown\nexit\ninterface port-channel 1\n no switchport\n ip address 10.0.12.1 255.255.255.252\n no shutdown\nexit\ninterface fa0/1\n no switchport\n ip address 192.168.10.1 255.255.255.0\n no shutdown\nexit\nip route 192.168.20.0 255.255.255.0 10.0.12.2\nend"],["SW2設定","enable\nconfigure terminal\nip routing\ninterface range g0/1 - 2\n no switchport\n no ip address\n channel-group 1 mode active\n no shutdown\nexit\ninterface port-channel 1\n no switchport\n ip address 10.0.12.2 255.255.255.252\n no shutdown\nexit\ninterface fa0/1\n no switchport\n ip address 192.168.20.1 255.255.255.0\n no shutdown\nexit\nip route 192.168.10.0 255.255.255.0 10.0.12.1\nend"],["正常試験","show etherchannel summary / show interfaces port-channel 1 / show ip interface brief / show ip route。Po1がrouted/in-use（通常RU）、両メンバーがbundled（通常P）、両方向PC間ping成功を確認。フラグはIOS差あり。正常.pktを別保存。IPは物理メンバーではなくPo1に設定する。"],["障害A・復旧","SW1 Gi0/1をshutdown。Po1に残るGi0/2で疎通が継続することを確認し、停止時間を記録。no shutdownで2本に復旧。個別フローの帯域が2倍になるとは限らない。"],["障害B・復旧","正常状態からSW1の両メンバーをshutdown。Po1と静的経路、両方向pingの変化を観測。両方no shutdownで復元し、Po1・経路・疎通を再確認。未収束や非対応はPASSにしない。"],["証跡・切戻し","正常・片系断・全断・復旧時のshow出力とping、設定差分を保存。必要なら正常.pktを開き直す。L2 EtherChannelとの違い、LACPの役割と経路の依存関係を説明する。既存13 Labの採点対象外。"]]});
export function l3ChannelHtml(){return '<section class="subcard"><h3>'+escape(l3ChannelLab.id+' · '+l3ChannelLab.title)+'</h3><p class="muted">補完教材 / CCNA v1.1 2.4 / 実機・Packet Tracer未検証 / 採点対象外</p>'+l3ChannelLab.sections.map(([title,body])=>'<details><summary>'+escape(title)+'</summary><pre>'+escape(body)+'</pre></details>').join('')+'</section>';}
