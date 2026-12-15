// Restricted configuration model: no IOS execution. Full lines or explicitly supported aliases only.
export const buildTopics=Object.freeze(['VLAN / trunk build','Static routing build','OSPF build','Extended ACL build','NAT overload build','DHCP server build']);
export function buildQuestion(topic,variant){
 if(!Number.isInteger(topic)||topic<0||topic>=buildTopics.length||!Number.isInteger(variant)||variant<0||variant>=200)throw Error('Invalid build question');
 const a=10+variant%20*2,b=a+1,n=20+Math.floor(variant/4),m=100+Math.floor(variant/4);
 if(topic===0){
 const p=1+Math.floor(variant/20),q=p+10;
 return {prompt:'新規2960。SW1 Fa0/'+p+' はVLAN '+a+'、Fa0/'+q+' はVLAN '+b+'。Gi0/1は対向SWへのTrunk、Native VLAN 1、許可VLANは '+a+','+b+' のみ。VLAN作成と全3ポートの設定を、グローバル設定モードから投入する形式で記述。各ポートを有効化。',sections:{['vlan '+a]:[],['vlan '+b]:[],['interface fa0/'+p]:['switchport mode access','switchport access vlan '+a,'no shutdown'],['interface fa0/'+q]:['switchport mode access','switchport access vlan '+b,'no shutdown'],'interface gi0/1':['switchport mode trunk','switchport trunk allowed vlan '+a+','+b,'no shutdown']},optional:{'interface gi0/1':['switchport trunk native vlan 1']},global:[],hint:'VLAN作成、Accessポート設定、Trunk設定の3段階。各interfaceの設定をexitで区切る。'};
 }
 if(topic>=2){
 const k=variant%4, lanNet='192.168.'+n+'.0', lanIp='192.168.'+n+'.1', transNet='10.'+n+'.'+(k*4), transIp='10.'+n+'.'+(k*4+1), rid='10.255.'+n+'.'+(k+1);
 const lanIf='interface gi0/0',wanIf='interface gi0/1';
 const lanBase=['ip address '+lanIp+' 255.255.255.0','no shutdown'];
 if(topic===2){
 const proc=10+k, area=0;
 return {prompt:'新規R1。Gi0/0 LAN '+lanIp+'/24、Gi0/1 transit '+transIp+'/30。両ポート有効化。OSPF process '+proc+'、Router ID '+rid+'、Area '+area+' にLANとtransitの正確なnetwork wildcardを広告。LANだけpassive。対向R2は同一area・transitで設定済み。router ospfモードのnetwork方式を使用。',sections:{[lanIf]:lanBase,[wanIf]:['ip address '+transIp+' 255.255.255.252','no shutdown'],['router ospf '+proc]:['router-id '+rid,'network '+lanNet+' 0.0.0.255 area 0','network '+transNet+' 0.0.0.3 area 0','passive-interface gi0/0']},optional:{},global:[],hint:'interface設定の後、router ospfモードでrouter-id、network、passive-interfaceを設定する。'};
 }
 if(topic===3){
 const name='web-filter-'+n+'-'+k, dst='192.168.'+m+'.10', src='192.168.'+n+'.'+(10+k);
 const block='deny tcp host '+src+' host '+dst+' eq 80',allow='permit ip any any',acl='ip access-list extended '+name;
 return {prompt:'R1のLAN側Gi0/0は既に設定済み。'+src+' から '+dst+' へのTCP宛先80だけ拒否し、それ以外のIPv4通信は許可。名前付き拡張ACL '+name+' を作成し、Gi0/0のin方向へ適用。ACL名は指定の小文字で統一する。シーケンス番号なし・指定のhost/any構文を使用。',sections:{[acl]:[block,allow],[lanIf]:['ip access-group '+name+' in']},optional:{},global:[],ordered:[acl],hint:'拡張ACLは上から最初に一致するルールを適用。限定denyの後にpermit ip any anyを置き、送信元側interfaceへin方向に適用。'};
 }
 if(topic===4){
 const acl=10+k, wan='203.0.113.'+(k*4+1), gateway='203.0.113.'+(k*4+2);
 return {prompt:'新規R1。LAN Gi0/0 '+lanIp+'/24、WAN Gi0/1 '+wan+'/30、上流GW '+gateway+'。両ポート有効化。標準ACL番号 '+acl+' でLAN '+lanNet+'/24 のみを選択し、Gi0/1のIPでPAT(overload)を構成。default routeも追加。上流経路は設定済み。',sections:{[lanIf]:[...lanBase,'ip nat inside'],[wanIf]:['ip address '+wan+' 255.255.255.252','no shutdown','ip nat outside']},optional:{},global:['access-list '+acl+' permit '+lanNet+' 0.0.0.255','ip nat inside source list '+acl+' interface gi0/1 overload','ip route 0.0.0.0 0.0.0.0 '+gateway],hint:'inside/outsideを各interfaceへ。標準ACLで変換対象を指定し、外向きinterfaceを使ったoverloadとdefault routeを追加。'};
 }
 const pool='lan-'+n+'-'+k, last=20+k, dns='192.168.'+m+'.10';
 return {prompt:'新規R1。Gi0/0 '+lanIp+'/24 を有効化。IOS DHCP serverでpool '+pool+' を作成し、'+lanNet+'/24 を配布。'+lanIp+' から192.168.'+n+'.'+last+' まで除外。default-router '+lanIp+'、DNS '+dns+'。外部DNSへの経路は設定済み。',sections:{[lanIf]:lanBase,['ip dhcp pool '+pool]:['network '+lanNet+' 255.255.255.0','default-router '+lanIp,'dns-server '+dns]},optional:{},global:['ip dhcp excluded-address '+lanIp+' 192.168.'+n+'.'+last],globalFirst:true,hint:'除外範囲はグローバル設定、network/default-router/dns-serverはDHCP poolモード。'};
 }
 const lan='192.168.'+n+'.1',transit='10.'+n+'.0.1',dst='192.168.'+m+'.0',hop='10.'+n+'.0.2';
 return {prompt:'R1のGi0/0を '+lan+'/24、Gi0/1を '+transit+'/30 に設定し有効化する。R2の '+hop+' 経由で '+dst+'/24 へ静的経路を設定。R2側と復路は設定済み。新規ルータのグローバル設定モードからConfigを記述。',sections:{'interface gi0/0':['ip address '+lan+' 255.255.255.0','no shutdown'],'interface gi0/1':['ip address '+transit+' 255.255.255.252','no shutdown']},optional:{},global:['ip route '+dst+' 255.255.255.0 '+hop],hint:'各interfaceのIP・mask・有効化、最後にグローバル設定で宛先経路を追加する。'};
}
function norm(s){return s.trim().toLowerCase().replace(/\s+/g,' ').replace(/^(?:int|interface) (?:gigabitethernet|gi|g)(?=\d)/,'interface gi').replace(/^(?:int|interface) (?:fastethernet|fa|f)(?=\d)/,'interface fa').replace(/^no shut$/,'no shutdown').replace(/\s*,\s*/g,',').replace(/^(switchport trunk allowed vlan )([0-9,]+)$/,(_,a,b)=>a+b.split(',').map(Number).sort((x,y)=>x-y).join(','));}
export function gradeBuild(q,config){
 const seen=new Map(),globals=new Set(),errors=[],orderedLines=new Map();let context=null,ended=false;
 for(const raw of String(config??'').split(/\r?\n/)){
 const line=norm(raw);if(!line||line.startsWith('!'))continue;
 if(q.ordered?.length&&/^(?:ip access-list extended|ip access-group)\s+/i.test(raw.trim())){const name=raw.trim().split(/\s+/)[line.startsWith('ip access-list')?3:2];if(!name||name!==name.toLowerCase()){errors.push('ACL名は指定の小文字で統一: '+name);continue;}}
 if(ended){errors.push('end後のコマンド: '+line);continue;}
 if(line==='end'){ended=true;context=null;continue;}
 if(line==='exit'){if(context===null)errors.push('余分なexit');context=null;continue;}
 if(Object.hasOwn(q.sections,line)){
 if(context!==null){errors.push('exitなしのモード遷移: '+line);continue;}
 context=line;if(!seen.has(line))seen.set(line,new Set());continue;
 }
 if(context===null&&q.global.includes(line)){globals.add(line);continue;}
 if(context!==null&&(q.sections[context].includes(line)||(q.optional[context]||[]).includes(line))){seen.get(context).add(line);if(q.ordered?.includes(context)){const seq=orderedLines.get(context)||[];seq.push(line);orderedLines.set(context,seq);}continue;}
 errors.push('未対応または要件外のコマンド: '+line);
 }
 const checks=[];
 for(const [section,commands] of Object.entries(q.sections)){
 const present=seen.has(section);checks.push({label:section,ok:present});
 for(const cmd of commands)checks.push({label:section+' → '+cmd,ok:present&&seen.get(section).has(cmd)});
 }
 for(const section of q.ordered||[]){const actual=orderedLines.get(section)||[],expected=q.sections[section];checks.push({label:section+' → rule order',ok:actual.length===expected.length&&actual.every((x,i)=>x===expected[i])});}
 for(const cmd of q.global)checks.push({label:cmd,ok:globals.has(cmd)});
 return {checks,errors,passed:errors.length===0&&checks.every(c=>c.ok)};
}
export function buildSolution(q){return [...(q.globalFirst?q.global:[]),...Object.entries(q.sections).flatMap(([s,cmds])=>[s,...cmds.map(c=>' '+c),'exit']),...(q.globalFirst?[]:q.global),'end'].join('\n');}
