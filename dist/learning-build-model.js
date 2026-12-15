// Restricted configuration model: no IOS execution. Full lines or explicitly supported aliases only.
export const buildTopics=['VLAN / trunk build','Static routing build'];
export function buildQuestion(topic,variant){
 if(!Number.isInteger(topic)||topic<0||topic>=2||!Number.isInteger(variant)||variant<0||variant>=200)throw Error('Invalid build question');
 const a=10+variant%20*2,b=a+1,n=20+Math.floor(variant/4),m=100+Math.floor(variant/4);
 if(topic===0){
 const p=1+Math.floor(variant/20),q=p+10;
 return {prompt:'新規2960。SW1 Fa0/'+p+' はVLAN '+a+'、Fa0/'+q+' はVLAN '+b+'。Gi0/1は対向SWへのTrunk、Native VLAN 1、許可VLANは '+a+','+b+' のみ。VLAN作成と全3ポートの設定を、グローバル設定モードから投入する形式で記述。各ポートを有効化。',sections:{['vlan '+a]:[],['vlan '+b]:[],['interface fa0/'+p]:['switchport mode access','switchport access vlan '+a,'no shutdown'],['interface fa0/'+q]:['switchport mode access','switchport access vlan '+b,'no shutdown'],'interface gi0/1':['switchport mode trunk','switchport trunk allowed vlan '+a+','+b,'no shutdown']},optional:{'interface gi0/1':['switchport trunk native vlan 1']},global:[],hint:'VLAN作成、Accessポート設定、Trunk設定の3段階。各interfaceの設定をexitで区切る。'};
 }
 const lan='192.168.'+n+'.1',transit='10.'+n+'.0.1',dst='192.168.'+m+'.0',hop='10.'+n+'.0.2';
 return {prompt:'R1のGi0/0を '+lan+'/24、Gi0/1を '+transit+'/30 に設定し有効化する。R2の '+hop+' 経由で '+dst+'/24 へ静的経路を設定。R2側と復路は設定済み。新規ルータのグローバル設定モードからConfigを記述。',sections:{'interface gi0/0':['ip address '+lan+' 255.255.255.0','no shutdown'],'interface gi0/1':['ip address '+transit+' 255.255.255.252','no shutdown']},optional:{},global:['ip route '+dst+' 255.255.255.0 '+hop],hint:'各interfaceのIP・mask・有効化、最後にグローバル設定で宛先経路を追加する。'};
}
function norm(s){return s.trim().toLowerCase().replace(/\s+/g,' ').replace(/^(?:int|interface) (?:gigabitethernet|gi|g)(?=\d)/,'interface gi').replace(/^(?:int|interface) (?:fastethernet|fa|f)(?=\d)/,'interface fa').replace(/^no shut$/,'no shutdown').replace(/\s*,\s*/g,',').replace(/^(switchport trunk allowed vlan )([0-9,]+)$/,(_,a,b)=>a+b.split(',').map(Number).sort((x,y)=>x-y).join(','));}
export function gradeBuild(q,config){
 const seen=new Map(),globals=new Set(),errors=[];let context=null,ended=false;
 for(const raw of String(config??'').split(/\r?\n/)){
 const line=norm(raw);if(!line||line.startsWith('!'))continue;
 if(ended){errors.push('end後のコマンド: '+line);continue;}
 if(line==='end'){ended=true;context=null;continue;}
 if(line==='exit'){if(context===null)errors.push('余分なexit');context=null;continue;}
 if(Object.hasOwn(q.sections,line)){
 if(context!==null){errors.push('exitなしのモード遷移: '+line);continue;}
 context=line;if(!seen.has(line))seen.set(line,new Set());continue;
 }
 if(context===null&&q.global.includes(line)){globals.add(line);continue;}
 if(context!==null&&(q.sections[context].includes(line)||(q.optional[context]||[]).includes(line))){seen.get(context).add(line);continue;}
 errors.push('未対応または要件外のコマンド: '+line);
 }
 const checks=[];
 for(const [section,commands] of Object.entries(q.sections)){
 const present=seen.has(section);checks.push({label:section,ok:present});
 for(const cmd of commands)checks.push({label:section+' → '+cmd,ok:present&&seen.get(section).has(cmd)});
 }
 for(const cmd of q.global)checks.push({label:cmd,ok:globals.has(cmd)});
 return {checks,errors,passed:errors.length===0&&checks.every(c=>c.ok)};
}
export function buildSolution(q){return [...Object.entries(q.sections).flatMap(([s,cmds])=>[s,...cmds.map(c=>' '+c),'exit']),...q.global,'end'].join('\n');}
