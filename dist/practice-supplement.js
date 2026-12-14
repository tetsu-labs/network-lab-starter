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
