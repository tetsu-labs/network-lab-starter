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
  if(!l||l.id!=='INC-04'||!id)return l;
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
  const number=n=>new RegExp('(?:^|[^0-9])'+n+'(?:[^0-9]|$)').test(reason);
  return /vlan/i.test(reason)&&number(v.good)&&number(v.bad)&&new RegExp('(?:fa|fastethernet|f)0/'+v.port+'(?![0-9])','i').test(reason);
}
// Relevant auxiliary observations only; no invented router output on a switch.
export function vlanVariantObservation(l,cmd,fixed){
  const v=l.parameters;if(!v)return null;
  const port='Fa0/'+v.port,peer='Fa0/'+v.peer;
  if(cmd==='show interfaces status')return 'Port Status Vlan\n'+port+' connected '+(fixed?v.good:v.bad)+'\n'+peer+' connected '+v.good+'\nGi0/1 connected trunk';
  if(cmd==='show ip interface brief')return 'Switch physical ports have no routed IP.\n'+port+' up/up, '+peer+' up/up, Gi0/1 up/up';
  if(cmd==='show interfaces trunk')return 'Gi0/1 on 802.1q trunking 1\nVlans allowed on trunk: '+v.good+','+v.bad;
  if(cmd==='show running-config')return 'interface FastEthernet0/'+v.port+'\n switchport mode access\n switchport access vlan '+(fixed?v.good:v.bad)+'\n! 関連部分のみ';
  if(cmd==='show logging')return '%SYS-5-CONFIG_I: Configured from console';
  if(cmd==='show ip route'||cmd.startsWith('ping ')||cmd.startsWith('traceroute ')||cmd.startsWith('show ip ospf')||cmd.startsWith('show ip nat')||cmd.startsWith('show spanning-tree'))return '% この可変Labでは未モデル化。端末疎通はtest connectivityを使用。';
  return null;
}
