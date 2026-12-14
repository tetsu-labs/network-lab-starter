// Versioned INC-04 pilot. Base scenario IDs and old records remain unchanged.
export const vlanVariants=Object.freeze([
  Object.freeze({id:'vlan-v1-a',good:110,bad:120,port:3,peer:4,lan:41,other:42}),
  Object.freeze({id:'vlan-v1-b',good:210,bad:220,port:5,peer:6,lan:51,other:52}),
  Object.freeze({id:'vlan-v1-c',good:310,bad:320,port:7,peer:8,lan:61,other:62})
]);
export function selectVlanVariant(random=Math.random){
  const n=random();if(!Number.isFinite(n)||n<0||n>=1)throw new RangeError('Invalid random value');
  return vlanVariants[Math.floor(n*vlanVariants.length)].id;
}
export function variantFor(l,id){
  if(!l||!id)return l;
  if(l.id==='INC-01')return ospfVariant(l,id);
  if(l.id==='INC-05')return trunkVariant(l,id);
  if(l.id==='INC-07')return relayVariant(l,id);
  if(l.id!=='INC-04')return l;
  const v=vlanVariants.find(x=>x.id===id);if(!v)return l;
  const port='Fa0/'+v.port,peer='Fa0/'+v.peer,full='FastEthernet0/'+v.port;
  return {...l,variantId:v.id,parameters:v,
    symptom:'SW1のVLAN'+v.good+'端末だけが192.168.'+v.lan+'.1に届きません。物理リンクは正常です。',
    bad:'VLAN Name        Status  Ports\n'+v.good+' SALES active '+peer+'\n'+v.bad+' DEV active '+port,
    good:'VLAN Name        Status  Ports\n'+v.good+' SALES active '+port+', '+peer+'\n'+v.bad+' DEV active',
    inject:'interface '+full+'\nswitchport access vlan '+v.bad,
    fix:'interface '+full+'\nswitchport access vlan '+v.good,
    rollback:'interface '+full+'\nswitchport access vlan '+v.good,
    cause:'SW1 '+port+'がVLAN'+v.bad+'に誤収容。正常はVLAN'+v.good+'。',
    tests:[port+'のVLAN'+v.good+'所属','PCから192.168.'+v.lan+'.1へのping','VLAN'+v.bad+'の既存通信を維持']};
}
export function variantCauseMatches(l,reason){
  const v=l.parameters;if(!v)return true;
  if(l.id==='INC-01')return /hello/i.test(reason)&&/不一致|mismatch/i.test(reason)&&hasNumber(reason,v.hello)&&hasNumber(reason,v.expected)&&new RegExp('(?:gi|gigabitethernet|g)0/'+v.port+'(?![0-9])','i').test(reason);
  if(l.id==='INC-05')return /trunk|トランク/i.test(reason)&&/欠落|許可|除外|missing|allowed/i.test(reason)&&hasNumber(reason,v.good)&&new RegExp('(?:gi|gigabitethernet|g)0/'+v.port+'(?![0-9])','i').test(reason);
  if(l.id==='INC-07')return /helper|relay|リレー/i.test(reason)&&reason.includes(v.server)&&new RegExp('(?:gi|gigabitethernet|g)0/'+v.port+'(?![0-9])','i').test(reason)&&/欠落|未設定|missing|なし|設定漏れ/i.test(reason);
  const number=n=>new RegExp('(?:^|[^0-9])'+n+'(?:[^0-9]|$)').test(reason);
  return /vlan/i.test(reason)&&number(v.good)&&number(v.bad)&&new RegExp('(?:fa|fastethernet|f)0/'+v.port+'(?![0-9])','i').test(reason);
}
// Relevant auxiliary observations only; no invented router output on a switch.
export function vlanVariantObservation(l,cmd,fixed){
  const v=l.parameters;if(!v)return null;
  if(l.id==='INC-01')return ospfObservation(l,cmd,fixed);
  if(l.id==='INC-05')return trunkObservation(l,cmd,fixed);
  if(l.id==='INC-07')return relayObservation(l,cmd,fixed);
  const port='Fa0/'+v.port,peer='Fa0/'+v.peer;
  if(cmd==='show interfaces status')return 'Port Status Vlan\n'+port+' connected '+(fixed?v.good:v.bad)+'\n'+peer+' connected '+v.good+'\nGi0/1 connected trunk';
  if(cmd==='show ip interface brief')return 'Switch physical ports have no routed IP.\n'+port+' up/up, '+peer+' up/up, Gi0/1 up/up';
  if(cmd==='show interfaces trunk')return 'Gi0/1 on 802.1q trunking 1\nVlans allowed on trunk: '+v.good+','+v.bad;
  if(cmd==='show running-config')return 'interface FastEthernet0/'+v.port+'\n switchport mode access\n switchport access vlan '+(fixed?v.good:v.bad)+'\n! 関連部分のみ';
  if(cmd==='show logging')return '%SYS-5-CONFIG_I: Configured from console';
  if(cmd==='show ip route'||cmd.startsWith('ping ')||cmd.startsWith('traceroute ')||cmd.startsWith('show ip ospf')||cmd.startsWith('show ip nat')||cmd.startsWith('show spanning-tree'))return '% この可変Labでは未モデル化。端末疎通はtest connectivityを使用。';
  return null;
}

const hasNumber=(text,n)=>new RegExp('(?:^|[^0-9])'+n+'(?:[^0-9]|$)').test(text);
const freezeRows=rows=>Object.freeze(rows.map(Object.freeze));
export const trunkVariants=freezeRows([
 {id:'trunk-v1-a',good:130,other:140,port:1,lan:71,peerLan:72},
 {id:'trunk-v1-b',good:230,other:240,port:2,lan:81,peerLan:82},
 {id:'trunk-v1-c',good:330,other:340,port:1,lan:91,peerLan:92}
]);
export const relayVariants=freezeRows([
 {id:'relay-v1-a',port:0,upstream:1,lan:101,server:'192.168.151.10'},
 {id:'relay-v1-b',port:1,upstream:2,lan:102,server:'192.168.152.20'},
 {id:'relay-v1-c',port:2,upstream:0,lan:103,server:'192.168.153.30'}
]);
export function selectIncidentVariant(id,policy,random=Math.random){
 if(id==='INC-04'&&policy>=1)return selectVlanVariant(random);
 if(policy!==2&&policy!==3)return undefined;
 const rows=id==='INC-05'?trunkVariants:id==='INC-07'?relayVariants:id==='INC-01'&&policy===3?ospfVariants:null;
 if(!rows)return undefined;
 const n=random();if(!Number.isFinite(n)||n<0||n>=1)throw new RangeError('Invalid random value');
 return rows[Math.floor(n*rows.length)].id;
}
function trunkVariant(l,id){
 const v=trunkVariants.find(x=>x.id===id);if(!v)return l;
 const prefix='interface GigabitEthernet0/'+v.port+'\n',allowed=v.good+','+v.other;
 const table='Port  Mode  Encapsulation Status    Native vlan\nGi0/'+v.port+' on    802.1q        trunking  1\nVlans allowed on trunk: ';
 return {...l,variantId:id,parameters:v,
 symptom:'VLAN'+v.good+'の端末は同じSW内では通信できますが、SW間では失敗します。VLAN'+v.other+'は正常です。',
 bad:table+v.other,good:table+allowed,
 inject:prefix+'switchport trunk allowed vlan '+v.other,
 fix:prefix+'switchport trunk allowed vlan add '+v.good,
 rollback:prefix+'switchport trunk allowed vlan '+allowed,
 cause:'Gi0/'+v.port+'のTrunk許可VLANから'+v.good+'が欠落。',
 tests:['TrunkでVLAN'+v.good+'/'+v.other+'を許可','SWを跨ぐVLAN'+v.good+'疎通','VLAN'+v.other+'疎通を維持']};
}
function relayVariant(l,id){
 const v=relayVariants.find(x=>x.id===id);if(!v)return l;
 const iface='GigabitEthernet0/'+v.port,prefix='interface '+iface+'\n',ip='192.168.'+v.lan+'.1';
 const config=prefix+' ip address '+ip+' 255.255.255.0\n';
 return {...l,variantId:id,parameters:v,
 symptom:'192.168.'+v.lan+'.0/24の端末が別LANのDHCPサーバー'+v.server+'からIPを取得できません。固定IPではサーバーへ到達できます。',
 cmd:'show running-config interface '+iface,
 bad:config+'! ip helper-address not configured',good:config+' ip helper-address '+v.server,
 inject:prefix+'no ip helper-address '+v.server,fix:prefix+'ip helper-address '+v.server,rollback:prefix+'ip helper-address '+v.server,
 cause:'Gi0/'+v.port+'のDHCP Relay（ip helper-address '+v.server+'）が欠落。',
 tests:['DHCPを再取得','192.168.'+v.lan+'.0/24・Gateway '+ip+'の確認','Gateway・'+v.server+'への疎通']};
}
const unavailable='% この可変Labでは未モデル化。端末疎通はtest connectivityを使用。';
function trunkObservation(l,cmd,fixed){
 const v=l.parameters,port='Gi0/'+v.port;
 if(cmd==='show interfaces status')return 'Port Status Vlan\n'+port+' connected trunk\nFa0/1 connected '+v.good+'\nFa0/2 connected '+v.other;
 if(cmd==='show ip interface brief')return 'Switch physical ports have no routed IP.\n'+port+' up/up, Fa0/1 up/up, Fa0/2 up/up';
 if(cmd==='show vlan brief')return 'VLAN Name Status Ports\n'+v.good+' SALES active Fa0/1\n'+v.other+' DEV active Fa0/2';
 if(cmd==='show running-config')return 'interface GigabitEthernet0/'+v.port+'\n switchport mode trunk\n switchport trunk allowed vlan '+(fixed?v.good+','+v.other:v.other);
 if(cmd==='show logging')return '%SYS-5-CONFIG_I: Configured from console';
 if(cmd.startsWith('show ')||cmd.startsWith('ping ')||cmd.startsWith('traceroute '))return unavailable;
 return null;
}
function relayObservation(l,cmd,fixed){
 const v=l.parameters,serverNet=v.server.split('.').slice(0,3).join('.'),client='192.168.'+v.lan;
 if(cmd==='show ip interface brief')return 'Interface IP-Address Status Protocol\nGigabitEthernet0/'+v.port+' '+client+'.1 up up\nGigabitEthernet0/'+v.upstream+' '+serverNet+'.1 up up';
 if(cmd==='show ip route')return 'C '+client+'.0/24 is directly connected, Gi0/'+v.port+'\nC '+serverNet+'.0/24 is directly connected, Gi0/'+v.upstream;
 if(cmd==='show running-config')return fixed?l.good:l.bad;
 if(cmd==='ping '+v.server)return '!!!!!\nSuccess rate is 100 percent (5/5)\n! Router自身からの到達性。DHCP取得はtest connectivityで確認。';
 if(cmd==='show logging')return '%SYS-5-CONFIG_I: Configured from console';
 if(cmd.startsWith('show ')||cmd.startsWith('ping ')||cmd.startsWith('traceroute '))return unavailable;
 return null;
}
export function variantTopology(l){
 const v=l.parameters;if(!v)return '';
 if(l.id==='INC-01')return 'R1 — R2 — R3 — R1（三角形）。Area 0 / Transit '+v.net+'.0/30, '+v.net+'.4/30, '+v.net+'.8/30。R2の隣接を観測し、両端の設定を比較。';
 if(l.id==='INC-05')return 'PC — SW1 — SW2 — PC / VLAN'+v.good+' (192.168.'+v.lan+'.0/24), VLAN'+v.other+' (192.168.'+v.peerLan+'.0/24)。正常設計では両VLANをTrunkで許可。';
 if(l.id==='INC-07')return 'Client 192.168.'+v.lan+'.0/24 — R1 — DHCP Server '+v.server+'。Gateway 192.168.'+v.lan+'.1。対象インターフェースは観測で確認。';
 return 'PC 192.168.'+v.lan+'.0/24 — SW1 — Gateway 192.168.'+v.lan+'.1。正常設計 VLAN'+v.good+' / VLAN'+v.bad+'（192.168.'+v.other+'.0/24）。';
}
export function variantHelp(l){
 if(!l.parameters)return null;
 if(l.id==='INC-01')return ['show ip interface brief','show ip ospf neighbor','show peer ospf timers','show ip ospf interface GigabitEthernet0/1','show ip ospf interface GigabitEthernet0/2','show ip route','show running-config','show logging','test connectivity','configure terminal → 設定行 → end'].join('\n');
 if(l.id==='INC-07')return ['show ip interface brief','show ip route','show running-config','show running-config interface GigabitEthernet0/0','show running-config interface GigabitEthernet0/1','show running-config interface GigabitEthernet0/2','ping '+l.parameters.server,'show logging','test connectivity','configure terminal → 設定行 → end'].join('\n');
 return ['show vlan brief','show interfaces trunk','show interfaces status','show ip interface brief','show running-config','show logging','test connectivity','configure terminal → 設定行 → end'].join('\n');
}

export const ospfVariants=freezeRows([
 {id:'ospf-v1-a',port:2,hello:15,expected:10,net:'10.21.0'},
 {id:'ospf-v1-b',port:1,hello:25,expected:10,net:'10.22.0'},
 {id:'ospf-v1-c',port:2,hello:30,expected:10,net:'10.23.0'}
]);
function ospfVariant(l,id){
 const v=ospfVariants.find(x=>x.id===id);if(!v)return l;
 const iface='GigabitEthernet0/'+v.port,peer=v.port===1?'R1':'R3',ip=v.net+(v.port===1?'.2':'.5');
 const prefix='interface '+iface+'\n';
 const row=(hello,count)=>iface+' is up, line protocol is up\nInternet Address '+ip+'/30, Area 0\nTimer intervals configured, Hello '+hello+', Dead 40\nAdjacent neighbor count is '+count;
 return {...l,variantId:id,parameters:v,
 symptom:'拠点間通信は維持されていますが、R2のOSPF隣接が1件消失。冗長性を復旧してください。',
 cmd:'show ip ospf interface '+iface,bad:row(v.hello,0),good:row(v.expected,1),
 inject:prefix+'ip ospf hello-interval '+v.hello,fix:prefix+'ip ospf hello-interval '+v.expected,rollback:prefix+'no ip ospf hello-interval',
 cause:'R2 Gi0/'+v.port+'のHello '+v.hello+'秒が対向'+peer+'のHello '+v.expected+'秒と不一致。',
 tests:['R2と'+peer+'の隣接FULL','R2の隣接2件','PC-HQ → PC-Aの疎通']};
}
function ospfObservation(l,cmd,fixed){
 const v=l.parameters,n=v.net;
 if(cmd==='show ip interface brief')return 'Interface IP-Address Status Protocol\nGigabitEthernet0/0 192.168.20.1 up up\nGigabitEthernet0/1 '+n+'.2 up up\nGigabitEthernet0/2 '+n+'.5 up up';
 if(cmd==='show ip ospf neighbor'){
  const entries=[['1.1.1.1',n+'.1',1],['3.3.3.3',n+'.6',2]];
  return 'Neighbor ID State Address\n'+entries.filter(x=>fixed||x[2]!==v.port).map(x=>x[0]+' FULL/- '+x[1]).join('\n');
 }
 if(cmd==='show ip ospf interface gigabitethernet0/'+v.port)return fixed?l.good:l.bad;
 if(cmd==='show ip ospf interface gigabitethernet0/'+(v.port===1?2:1))return 'GigabitEthernet0/'+(v.port===1?2:1)+' is up, line protocol is up\nTimer intervals configured, Hello 10, Dead 40\nAdjacent neighbor count is 1';
 if(cmd==='show running-config')return 'interface GigabitEthernet0/'+v.port+'\n ip ospf hello-interval '+(fixed?v.expected:v.hello);
 if(cmd==='show ip route')return 'C 192.168.20.0/24 is directly connected, Gi0/0\nO 192.168.10.0/24 via '+n+(!fixed&&v.port===1?'.6':'.1')+'\nO 192.168.30.0/24 via '+n+(!fixed&&v.port===2?'.1':'.6')+'\n! 経路抜粋';
 if(cmd==='show logging')return '%OSPF-5-ADJCHG: Process 1, neighbor state changed. Compare peer settings.';
 if(cmd==='show peer ospf timers')return 'R1 transit: Hello 10, Dead 40\nR3 transit: Hello 10, Dead 40';
 if(cmd.startsWith('show ')||cmd.startsWith('ping ')||cmd.startsWith('traceroute '))return unavailable;
 return null;
}
