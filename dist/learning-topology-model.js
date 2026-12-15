import {gradeBuild,buildSolution} from './learning-build-model.js';
// Deterministic topology families, not a packet or routing protocol emulator.
export const topologyCount=120;
export function topologyQuestion(id){
 if(!Number.isInteger(id)||id<0||id>=topologyCount)throw Error('Invalid topology variant');
 const family=id%3,k=Math.floor(id/3),n=20+k;
 const names=family===0?['R1','R2']:['R1','R2','R3'];
 const edges=family===0?[[0,1]]:family===1?[[0,1],[1,2]]:[[0,1],[1,2],[2,0]];
 const lans=names.map((name,i)=>({name,network:'192.168.'+(n+i*50)+'.0',gateway:'192.168.'+(n+i*50)+'.1',host:'192.168.'+(n+i*50)+'.10',port:'gi0/0'}));
 const nextPort=names.map(()=>1);
 const links=edges.map(([a,b],i)=>({a:names[a],b:names[b],ap:'gi0/'+nextPort[a]++,bp:'gi0/'+nextPort[b]++,network:'10.'+n+'.0.'+(i*4),aip:'10.'+n+'.0.'+(i*4+1),bip:'10.'+n+'.0.'+(i*4+2)}));
 const devices={};
 for(const [i,name] of names.entries()){
  const lan=lans[i],sections={['interface '+lan.port]:['ip address '+lan.gateway+' 255.255.255.0','no shutdown']};
  const networks=['network '+lan.network+' 0.0.0.255 area 0'];
  for(const l of links){
   if(l.a===name||l.b===name){const a=l.a===name;sections['interface '+(a?l.ap:l.bp)]=['ip address '+(a?l.aip:l.bip)+' 255.255.255.252','no shutdown'];networks.push('network '+l.network+' 0.0.0.3 area 0');}
  }
  sections['router ospf '+(10+i)]=['router-id 10.255.'+n+'.'+(i+1),...networks,'passive-interface '+lan.port];
  devices[name]={sections,optional:{},global:[]};
 }
 return {id,family:['2拠点','3拠点直列','3拠点三角冗長'][family],names,lans,links,devices,requirements:'新規2911ルータを使用。各LANにPCを1台配置し、表のIP・GWを使用する。全ルータでArea 0、network方式、正確なwildcard、LANのみpassive、全使用ポートを有効化。OSPF processはR1=10、R2=11、R3=12。Router IDは10.255.'+n+'.1〜3（存在する機器のみ）。各Configはグローバル設定モードから入力する。'};
}
export function gradeTopology(q,configs){
 const results={};for(const name of q.names)results[name]=gradeBuild(q.devices[name],configs?.[name]||'');
 const unexpected=Object.keys(configs||{}).filter(n=>!q.names.includes(n));
 // Reachability is a conservative acceptance model: only fully correct routers participate.
 const ready=new Set(q.names.filter(n=>results[n].passed));
 const adjacency=q.links.map(l=>({a:l.a,b:l.b,full:ready.has(l.a)&&ready.has(l.b)}));
 function reachable(a,b){const seen=new Set([a]),todo=[a];while(todo.length){const u=todo.pop();for(const l of adjacency){if(!l.full)continue;const v=l.a===u?l.b:l.b===u?l.a:null;if(v&&!seen.has(v)){seen.add(v);todo.push(v);}}}return ready.has(a)&&ready.has(b)&&seen.has(b);}
 const pairs=q.names.flatMap((a,i)=>q.names.slice(i+1).map(b=>({a,b,reachable:reachable(a,b)})));
 const passed=unexpected.length===0&&q.names.every(n=>results[n].passed)&&adjacency.every(l=>l.full)&&pairs.every(p=>p.reachable);
 return {results,unexpected,adjacency,pairs,passed};
}
export function topologySolutions(q){return Object.fromEntries(q.names.map(n=>[n,buildSolution(q.devices[n])]));}
export function nextTopology(history,random=Math.random){
 const used=new Set(history.map(a=>a.variant)),pool=Array.from({length:topologyCount},(_,i)=>i).filter(i=>!used.has(i));
 if(!pool.length)return null;const r=random();if(!Number.isFinite(r)||r<0||r>=1)throw Error('Invalid random');return pool[Math.floor(r*pool.length)];
}
export function validateTopologyHistory(history){
 if(!Array.isArray(history)||history.length>5000)throw Error('Invalid topology history');const ids=new Set();
 for(const a of history){
  if(!a||typeof a.id!=='string'||!a.id||a.id.length>100||ids.has(a.id)||!Number.isInteger(a.variant)||a.variant<0||a.variant>=topologyCount||typeof a.hint!=='boolean'||!Number.isFinite(Date.parse(a.date))||!Number.isFinite(a.seconds)||a.seconds<0||!a.configs||typeof a.configs!=='object'||Array.isArray(a.configs))throw Error('Invalid topology attempt');
  const q=topologyQuestion(a.variant);if(Object.keys(a.configs).length!==q.names.length||q.names.some(n=>!Object.hasOwn(a.configs,n)||typeof a.configs[n]!=='string'||a.configs[n].length>12000))throw Error('Invalid topology configs');ids.add(a.id);
 }return history;
}
