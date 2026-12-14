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
