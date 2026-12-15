// Independent learning pilot. Scores measure structured reasoning, not real device operation.
export const topics=['IPv4 subnet','VLAN / trunk','Static routing','STP','DHCP relay'];
const pick=(r,n)=>{const x=r();if(!Number.isFinite(x)||x<0||x>=1)throw Error('Invalid random');return Math.floor(x*n)};
export function question(topic,variant){
 if(!Number.isInteger(topic)||topic<0||topic>=topics.length||!Number.isInteger(variant)||variant<0||variant>=200)throw Error('Invalid question');
 const n=20+Math.floor(variant/4), v=10+variant%4*10, a=100+Math.floor(variant/4), b=v+1;
 switch(topic){
 case 0:{const prefix=[26,27,28,29][variant%4],size=2**(32-prefix),start=size*(1+Math.floor(variant/4)%(256/size-2));return {prompt:'PC 192.168.'+n+'.'+(start+2)+'/'+prefix+' のネットワークアドレスと最終使用可能ホストを求める。',fields:['Network IP','Last usable IP'],answers:['192.168.'+n+'.'+start,'192.168.'+n+'.'+(start+size-2)],hint:'ブロックサイズは 2^(32-prefix)。ブロードキャストの1つ前が最終ホスト。',reason:'ネットワーク境界はブロックサイズの倍数。'};}
 case 1:return {prompt:'SW間TrunkのSW1 allowedは '+v+','+b+'、SW2 allowedは '+v+'。VLAN '+b+' の端末だけ通信不能。SW2の対象interfaceは Gi0/1。復旧に必要なinterfaceと、元の2 VLANを許可するIOSコマンドを入力。',fields:['Interface','IOS command'],answers:['gi0/1','switchport trunk allowed vlan '+v+','+b],hint:'物理リンクでなく、両端の許可リストを比較。',reason:'片側の許可リスト欠落。元の許可リストを復元し両VLANを再試験。'};
 case 2:return {prompt:'R1は10.'+n+'.0.1/30、R2は10.'+n+'.0.2/30。R2配下の192.168.'+a+'.0/24へR1から静的経路を設定する。R2の復路は設定済み。R1のnext-hopとIOSコマンドを入力。',fields:['Next hop','IOS command'],answers:['10.'+n+'.0.2','ip route 192.168.'+a+'.0 255.255.255.0 10.'+n+'.0.2'],hint:'直接接続された対向ルータのIPをnext-hopにする。',reason:'宛先ネットワークとマスク、到達可能なnext-hopが必要。'};
 case 3:{const p=[4096,8192,12288,16384][variant%4];return {prompt:'単一VLAN。SW-A priority '+p+'、MAC 00:00:00:00:00:'+String(n).padStart(2,'0')+'、SW-B priority '+(variant%2?p:p+4096)+'、MAC 00:00:00:00:01:01。Root Bridge名と、選出に使う識別子の名称を入力。',fields:['Root (SW-A / SW-B)','Identifier (BID)'],answers:['sw-a','bid'],hint:'Bridge IDのpriorityを先に、同じならMACを比較。',reason:'小さいBIDが勝つ。'};}
 default:return {prompt:'Client VLAN '+v+' のR1 Gi0/0.'+v+' がGW。DHCPサーバーは別ネットワークの10.'+n+'.0.10。経路正常だがClientにIPが来ない。Relayを設定するinterfaceとIOSコマンドを入力。',fields:['Interface','IOS command'],answers:['gi0/0.'+v,'ip helper-address 10.'+n+'.0.10'],hint:'Clientのブロードキャストを受けるL3 interfaceに設定。',reason:'DHCP Relayはクライアント側L3 interfaceに設定する。'};
 }}
export const normalize=s=>String(s??'').trim().toLowerCase().replace(/\s+/g,' ').replace(/^gigabitethernet/,'gi').replace(/\s*,\s*/g,',');
export function grade(q,answers){return q.answers.map((a,i)=>normalize(a)===normalize(answers[i]));}
export function validateLearning(v){
 if(!v||v.schema!==1||!Array.isArray(v.attempts)||v.attempts.length>5000)throw Error('Invalid learning backup');
 const ids=new Set();
 for(const a of v.attempts){if(!a||typeof a.id!=='string'||!a.id||ids.has(a.id)||!['baseline','practice','post','review'].includes(a.mode)||!Number.isInteger(a.topic)||a.topic<0||a.topic>=topics.length||!Number.isInteger(a.variant)||a.variant<0||a.variant>=200||!Array.isArray(a.answers)||a.answers.length!==2||a.answers.some(x=>typeof x!=='string'||x.length>500)||typeof a.hint!=='boolean'||!Number.isFinite(Date.parse(a.date))||!Number.isFinite(a.seconds)||a.seconds<0)throw Error('Invalid learning attempt');ids.add(a.id);}
 return v;
}
export const emptyLearning=()=>({schema:1,attempts:[]});
export function mergeLearning(current,incoming){validateLearning(current);validateLearning(incoming);const by=new Map(current.attempts.map(a=>[a.id,a]));for(const a of incoming.attempts){if(!by.has(a.id))by.set(a.id,a);else if(JSON.stringify(by.get(a.id))!==JSON.stringify(a))throw Error('Conflicting learning attempt ID');}return validateLearning({schema:1,attempts:[...by.values()]});}
export function result(a){return grade(question(a.topic,a.variant),a.answers).every(Boolean)&&!a.hint;}
export function nextReview(attempts,topic){const xs=attempts.filter(a=>a.topic===topic&&['practice','review'].includes(a.mode)).sort((a,b)=>Date.parse(a.date)-Date.parse(b.date));if(!xs.length)return null;let streak=0;for(const a of xs)streak=result(a)?streak+1:0;return Date.parse(xs.at(-1).date)+86400000*([1,1,7,30][Math.min(streak,3)]);}
export function nextVariant(attempts,topic,random=Math.random){const used=new Set(attempts.filter(a=>a.topic===topic).map(a=>a.variant));const pool=Array.from({length:200},(_,i)=>i).filter(i=>!used.has(i));if(!pool.length)return null;return pool[pick(random,pool.length)];}
export function comparison(attempts){const rows=topics.map((_,topic)=>{const a=attempts.find(x=>x.topic===topic&&x.mode==='baseline'), b=attempts.find(x=>x.topic===topic&&x.mode==='post');return {topic,before:a?Number(result(a)):null,after:b?Number(result(b)):null};});const paired=rows.filter(x=>x.before!==null&&x.after!==null);return {rows,n:paired.length,before:paired.length?Math.round(100*paired.reduce((s,x)=>s+x.before,0)/paired.length):null,after:paired.length?Math.round(100*paired.reduce((s,x)=>s+x.after,0)/paired.length):null};}
