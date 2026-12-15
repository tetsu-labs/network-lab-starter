// Deterministic, restricted fault model. No IOS or Packet Tracer execution.
export const faultKeys=Object.freeze(['access','trunk','route','relay']);
export const faultPairs=Object.freeze(faultKeys.flatMap((a,i)=>faultKeys.slice(i+1).map(b=>Object.freeze([a,b]))));
export const variantCount=240;
export const observationKeys=Object.freeze(['access','trunk','route','relay','connectivity']);
export function scenario(id){
 if(!Number.isInteger(id)||id<0||id>=variantCount)throw Error('Invalid scenario');
 const k=Math.floor(id/6),pair=faultPairs[id%6],v=10+2*(k%20),other=v+1,n=20+k,remote=100+k;
 const port='fa0/'+(1+k%12),trunk='gi0/1',lan='192.168.'+n+'.0',dst='192.168.'+remote+'.0',hop='10.'+n+'.0.2',server='192.168.'+remote+'.10';
 const fixes={access:{device:'SW1',context:'interface '+port,command:'switchport access vlan '+v},trunk:{device:'SW2',context:'interface '+trunk,command:'switchport trunk allowed vlan '+v+','+other},route:{device:'R1',context:'global',command:'ip route '+dst+' 255.255.255.0 '+hop},relay:{device:'R1',context:'interface gi0/0.'+v,command:'ip helper-address '+server}};
 return {id,pair:[...pair],v,other,n,port,trunk,lan,dst,hop,server,fixes,topology:'Client — SW1 — SW2 — R1 — R2 — DHCP server',requirements:'Client VLAN '+v+'; 管理VLAN '+other+'; Client subnet '+lan+'/24; SW1 '+port+'; SW1/SW2 Gi0/1 trunk; R1 Gi0/0.'+v+' = 192.168.'+n+'.1; R1/R2 transit 10.'+n+'.0.1/30 ↔ '+hop+'/30; DHCP server '+server+'; R2復路・DHCP poolは正常。初期設定に異常がある。',observations:{access:'SW1 show vlan brief / show interfaces switchport',trunk:'SW1/SW2 show interfaces trunk',route:'R1 show ip route',relay:'R1 show running-config interface gi0/0.'+v,connectivity:'受入試験（模擬）'}};
}
export function connectivity(q,fixed=[]){
 const pending=new Set(q.pair.filter(k=>!fixed.includes(k))),local=!pending.has('access')&&!pending.has('trunk'),remote=local&&!pending.has('route');
 return {local,remote,dhcp:remote&&!pending.has('relay'),management:true};
}
export function observe(q,key,fixed=[]){
 if(!observationKeys.includes(key))throw Error('Unknown observation');
 const bad=k=>q.pair.includes(k)&&!fixed.includes(k);
 switch(key){
 case 'access':return 'SW1 '+q.port+' access VLAN '+(bad('access')?q.other:q.v)+'; link up';
 case 'trunk':return 'SW1 Gi0/1 trunk allowed '+q.v+','+q.other+'\nSW2 Gi0/1 trunk allowed '+(bad('trunk')?String(q.other):q.v+','+q.other)+'; links up; native一致';
 case 'route':return 'C '+q.lan+'/24\nC 10.'+q.n+'.0.0/30\n'+(bad('route')?'宛先 '+q.dst+'/24 の経路なし（default routeなし）':'S '+q.dst+'/24 via '+q.hop);
 case 'relay':return 'interface Gi0/0.'+q.v+'\n encapsulation dot1Q '+q.v+'\n ip address 192.168.'+q.n+'.1 255.255.255.0\n'+(bad('relay')?'! helper設定なし':' ip helper-address '+q.server);
 default:{const c=connectivity(q,fixed);return Object.entries(c).map(([k,v])=>({local:'固定IP試験端末→GW',remote:'固定IP試験端末→Server',dhcp:'Client DHCP取得',management:'独立した管理VLAN疎通'})[k]+': '+(v?'PASS':'FAIL')).join('\n');}
 }}
const norm=s=>String(s??'').trim().toLowerCase().replace(/\s+/g,' ').replace(/^(?:int|interface) (?:gigabitethernet|gi|g)(?=\d)/,'interface gi').replace(/^(?:int|interface) (?:fastethernet|fa|f)(?=\d)/,'interface fa').replace(/\s*,\s*/g,',').replace(/^(switchport trunk allowed vlan )([0-9,]+)$/,(_,a,b)=>a+b.split(',').map(Number).sort((x,y)=>x-y).join(','));
export function evaluateFix(q,device,context,command){
 const hit=faultKeys.find(k=>{const f=q.fixes[k];return norm(device)===norm(f.device)&&norm(context)===norm(f.context)&&norm(command)===norm(f.command)});
 return hit&&q.pair.includes(hit)?hit:null;
}
export function gradeCompound(q,a){
 const diagnosed=Array.isArray(a.diagnosed)&&a.diagnosed.length===q.pair.length&&new Set(a.diagnosed).size===q.pair.length&&q.pair.every(k=>a.diagnosed.includes(k));
 const fixed=[],wrong=[];
 for(const f of a.actions||[]){const k=evaluateFix(q,f.device,f.context,f.command);if(k&&!fixed.includes(k))fixed.push(k);else wrong.push(f);}
 let observed=Array.isArray(a.observed)&&q.pair.every(k=>a.observed.includes(k));
 let retest=Array.isArray(a.retests)&&['local','remote','dhcp','management'].every(k=>a.retests.includes(k));
 if(a.auditVersion===2){const evidence=a.events||[],before=new Set(),repairs=new Set(),after=new Set();let valid=true,next=0;for(const e of evidence){if(e.type==='observe'){if(q.pair.includes(e.key)&&!repairs.has(e.key))before.add(e.key);}else if(e.type==='apply'){if(e.index!==next||next>=a.actions.length){valid=false;continue;}const f=a.actions[next++],k=evaluateFix(q,f.device,f.context,f.command);if(k){if(!before.has(k))valid=false;repairs.add(k);}after.clear();}else if(e.type==='retest'){if(connectivity(q,[...repairs])[e.key]===true)after.add(e.key);}else valid=false;}observed=observed&&valid&&next===a.actions.length&&q.pair.every(k=>before.has(k));retest=retest&&valid&&next===a.actions.length&&['local','remote','dhcp','management'].every(k=>after.has(k));}
 const final=connectivity(q,fixed);
 const passed=diagnosed&&observed&&fixed.length===q.pair.length&&wrong.length===0&&retest&&Object.values(final).every(Boolean);
 return {diagnosed,observed,fixed,wrong,retest,final,passed,independent:passed&&!a.hint};
}
export function nextCompound(history,random=Math.random){
 const used=new Set(history.map(a=>a.variant)),pool=Array.from({length:variantCount},(_,i)=>i).filter(i=>!used.has(i));if(!pool.length)return null;
 const x=random();if(!Number.isFinite(x)||x<0||x>=1)throw Error('Invalid random');return pool[Math.floor(x*pool.length)];
}
export function validateCompoundHistory(history){
 if(!Array.isArray(history)||history.length>5000)throw Error('Invalid compound history');
 const ids=new Set(),str=(s,max)=>typeof s==='string'&&s.length<=max;
 for(const a of history){
 if(!a||!str(a.id,100)||!a.id||ids.has(a.id)||!Number.isInteger(a.variant)||a.variant<0||a.variant>=variantCount||typeof a.hint!=='boolean'||!Number.isFinite(Date.parse(a.date))||!Number.isFinite(a.seconds)||a.seconds<0||!Array.isArray(a.actions)||a.actions.length>20||a.actions.some(f=>!f||!str(f.device,20)||!str(f.context,100)||!str(f.command,300))||!Array.isArray(a.diagnosed)||a.diagnosed.length>4||a.diagnosed.some(k=>!faultKeys.includes(k))||!Array.isArray(a.observed)||a.observed.length>5||a.observed.some(k=>!observationKeys.includes(k))||!Array.isArray(a.retests)||a.retests.length>4||a.retests.some(k=>!['local','remote','dhcp','management'].includes(k)))throw Error('Invalid compound attempt');
 if(a.auditVersion!==undefined&&a.auditVersion!==2)throw Error('Invalid audit version');
 if(a.auditVersion===2&&(!Array.isArray(a.events)||a.events.length>200||a.events.some(e=>!e||!(e.type==='observe'&&observationKeys.includes(e.key)||e.type==='apply'&&Number.isInteger(e.index)&&e.index>=0&&e.index<a.actions.length||e.type==='retest'&&['local','remote','dhcp','management'].includes(e.key)))))throw Error('Invalid audit events');
 ids.add(a.id);
 }return history;
}
