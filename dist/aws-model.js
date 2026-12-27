import {assertSafeTree,safeRecordId} from './backup-security.js';
import {topics,services,fields,questions} from './aws-data.js';
const phases=['CCNA優先','Linux実践','AWS実践','Terraform実践'];
export function ensureAWS(host){if(!host.aws)host.aws={attempts:[],notes:{},queue:0,drQueue:0,phase:host.learningPhase||'CCNA優先'};const a=host.aws;a.queue=Math.max(0,Number(a.queue)||0)%topics.length;a.drQueue=Math.max(0,Number(a.drQueue)||0);a.phase=phases.includes(a.phase)?a.phase:'CCNA優先';return a}
export function validateAWS(data){assertSafeTree(data);if(!data||typeof data!=='object'||!Array.isArray(data.attempts)||!data.notes||typeof data.notes!=='object'||Array.isArray(data.notes))throw Error('AWSバックアップの形式が異なります');if(data.blindSeen!==undefined&&(!Array.isArray(data.blindSeen)||data.blindSeen.length>3||new Set(data.blindSeen).size!==data.blindSeen.length||data.blindSeen.some(id=>!incidents.some(c=>c.id===id))))throw Error('Invalid seen cases');for(const [name,note]of Object.entries(data.notes)){if(!name.trim()||['__proto__','constructor','prototype'].includes(name)||!Array.isArray(note)||note.length>fields.length||!note.every(v=>typeof v==='string'))throw Error('サービス手順の形式が不正です')}for(const a of data.attempts){if(!a||typeof a.topic!=='string'||!a.topic.trim()||!['30秒説明','DR問題','障害対応','Restore Test'].includes(a.type)||typeof a.pass!=='boolean'||!Number.isFinite(a.seconds)||a.seconds<0||!Number.isFinite(a.hints??0)||Number(a.hints??0)<0||typeof a.date!=='string'||!Number.isFinite(Date.parse(a.date))||typeof a.answer!=='string'||(a.id!==undefined&&!safeRecordId(a.id)))throw Error('試行記録の形式が不正です');if(a.blind!==undefined){const b=a.blind;if(!b||b.source!=='simulation'||!['lambda-throttle','iam-deny','vpc-route'].includes(b.caseId)||typeof b.first!=='boolean'||!Array.isArray(b.events)||b.events.length>1000||!b.events.every(e=>e&&['observe','diagnose','fix','check'].includes(e.action)&&Number.isFinite(e.at)&&typeof e.detail==='string')||![b.diagnosisSeconds,b.recoverySeconds].every(t=>t===null||Number.isFinite(t)&&t>=0&&t<=a.seconds)||a.pass&&(b.diagnosisSeconds===null||b.recoverySeconds===null))throw Error('模擬障害記録の形式が不正です');validateBlindEvidence(a)}for(const k of ['reason','weakness','question','evidence','rto','rpo','environment','postmortem','restore'])if(a[k]!==undefined&&typeof a[k]!=='string'&&typeof a[k]!=='number')throw Error('試行の入力欄が不正です')}return true}
function canonical(value){if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';if(value&&typeof value==='object')return '{'+Object.keys(value).filter(k=>k!=='id').sort().map(k=>JSON.stringify(k)+':'+canonical(value[k])).join(',')+'}';return JSON.stringify(value)}
export function mergeAWSBackup(host,data){validateAWS(data);const current=ensureAWS(host),merged=structuredClone(current),ids=new Set(merged.attempts.map(a=>a.id).filter(Boolean)),fingerprints=new Set(merged.attempts.map(canonical));merged.blindSeen=[...new Set([...(current.blindSeen||[]),...(data.blindSeen||[])])];let attempts=0,notes=0,conflicts=0;for(const a of data.attempts){const fp=canonical(a);if(a.id&&ids.has(a.id)||fingerprints.has(fp))continue;const copy=structuredClone(a);copy.id=copy.id||crypto.randomUUID();merged.attempts.push(copy);ids.add(copy.id);fingerprints.add(fp);attempts++}for(const [name,v]of Object.entries(data.notes)){if(!Object.hasOwn(merged.notes,name)){Object.defineProperty(merged.notes,name,{value:structuredClone(v),writable:true,enumerable:true,configurable:true});notes++}else if(canonical(merged.notes[name])!==canonical(v)){let n=name+'（旧AWS取込）',i=2;while(Object.hasOwn(merged.notes,n)&&canonical(merged.notes[n])!==canonical(v))n=name+'（旧AWS取込 '+i+++'）';if(!Object.hasOwn(merged.notes,n)){merged.notes[n]=structuredClone(v);notes++;conflicts++}}}if(!current.attempts.length&&!Object.keys(current.notes).length){merged.queue=Math.max(0,Number(data.queue)||0)%topics.length;merged.drQueue=Math.max(0,Number(data.drQueue)||0)}merged.attempts.sort((a,b)=>Date.parse(a.date)-Date.parse(b.date));host.aws=merged;syncAWSRecords(host);return `試行${attempts}件・手順${notes}件を統合しました。異なる手順${conflicts}件は別名で保持。`}
export function syncAWSRecords(host){const a=ensureAWS(host);for(const attempt of a.attempts){attempt.id=attempt.id||crypto.randomUUID();const id='aws-'+attempt.id,prev=host.records.find(r=>r.id===id),r={id,domain:'AWS',labId:id,cat:'AWS / '+attempt.topic,title:attempt.topic+' / '+attempt.type,finished:new Date(attempt.date).toISOString(),seconds:Number(attempt.seconds),hints:Number(attempt.hints)||0,passed:attempt.pass,manual:true,mode:attempt.type==='DR問題'?'AWS比較問題（自動採点）':attempt.type==='30秒説明'?'AWS説明（自己評価・時間確認）':attempt.blind?'AWS模擬障害（自動採点）':'AWS検証（自己申告）',correct:null,commands:[],checks:[],cause:attempt.reason||'',config:'',steps:attempt.answer||'',rollback:'',rollbackCondition:'手順を参照',evidence:attempt.evidence||'',symptom:attempt.question||attempt.type,missing:attempt.pass?[]:[attempt.weakness||'再練習'],aws:attempt,portfolio:prev?.portfolio||{role:'監視・障害切り分け',links:attempt.evidence||'',attachments:[]}};if(prev)Object.assign(prev,r);else host.records.push(r)}return host}
export function awsLabFor(host,id){const r=host.records.find(r=>r.labId===id&&r.aws);return r?{id,lab:'AWS訓練',symptom:r.aws.question||r.aws.type,tests:[]}:undefined}
export function awsIncident(r){const a=r.aws;return `# ${a.topic} / ${a.type}\n\n実施日: ${a.date}\n判定: ${a.pass?'合格':'要復習'}（${r.mode}）\n時間: ${a.seconds}秒 / ヒント: ${a.hints||0}回\n\n## 問い・再現条件\n${a.question||''}\n\n## 回答・復旧結果\n${a.answer}\n\n## 根拠\n${a.reason||''}\n\n## Postmortem\n${a.postmortem||''}\n\n## Restore Test\n${a.restore||''}\nRTO: ${a.rto??'未記録'}分 / RPO: ${a.rpo??'未記録'}分\n\n## 環境\n${a.environment||''}\n\n## 弱点\n${a.weakness||''}\n\n## 証跡\n${a.evidence||''}\n\n原因特定・復旧秒: ${a.blind?JSON.stringify([a.blind.diagnosisSeconds,a.blind.recoverySeconds]):'未記録'}\nAWSへの操作や実行結果の自動検証は行っていません。\n`}
export function awsSummary(host){const a=ensureAWS(host),mastered=topics.filter(t=>{const rs=a.attempts.filter(x=>x.type==='30秒説明'&&x.topic===t).slice(-3);return rs.length===3&&rs.every(x=>x.pass&&!x.hints&&x.seconds<=30)}).length;return {count:a.attempts.length,mastered,incidents:a.attempts.filter(x=>x.type==='障害対応'&&!x.blind).length,restore:a.attempts.filter(x=>x.type==='Restore Test').length,dr:questions.filter(q=>a.attempts.filter(x=>x.type==='DR問題'&&x.question===q[0]).at(-1)?.pass).length,questions:questions.length}}

// Offline incident decision exercises, not AWS API execution. All observations are fixtures.
const incidents=[
 {id:'lambda-throttle', symptom:'API の 429 が急増。Lambda の実行時間は平常値。', observation:'Throttles 増加 / ConcurrentExecutions が予約済み上限に到達', causes:['予約済み同時実行数の上限','S3 バケット消失','DNS レコード不存在'],fixes:['負荷を抑え、承認済み上限に戻す','バケットを削除する','DNS キャッシュを消す']},
 {id:'iam-deny', symptom:'アプリの S3 GetObject が AccessDenied。対象キーは存在する。', observation:'実行ロールに対象 ARN の s3:GetObject がない。明示的拒否はない。',causes:['実行ロールの許可不足','ALB ヘルスチェック失敗','CPU 使用率上昇'],fixes:['対象 ARN に必要最小限の GetObject を許可','全利用者に管理者権限を付与','ALB を再起動']},
 {id:'vpc-route', symptom:'プライベートサブネットからインターネットへの IPv4 接続が失敗。',observation:'NAT は正常。SG/NACL は許可。サブネット経路表にデフォルト経路がない。',causes:['NAT へのデフォルトルート欠落','IAM ロール名の不一致','Lambda 同時実行上限'],fixes:['対象経路表に NAT 宛ての 0.0.0.0/0 を復元','全ポートを開放','IAM ポリシーを削除']}
];
export function startAWSBlind(attempts,now=Date.now(),random=Math.random,started=[]){
 const seen=new Set([...started,...attempts.map(a=>a.blind?.caseId)]),fresh=incidents.filter(x=>!seen.has(x.id)),pool=fresh.length?fresh:incidents;
 const c=pool[Math.floor(random()*pool.length)];
 // Rotate distractors without leaking answer order.
 const order=[0,1,2];for(let i=2;i>0;i--){const j=Math.floor(random()*(i+1));[order[i],order[j]]=[order[j],order[i]]}
 const repair=[0,1,2];for(let i=2;i>0;i--){const j=Math.floor(random()*(i+1));[repair[i],repair[j]]=[repair[j],repair[i]]}
 return {caseId:c.id,first:!seen.has(c.id),start:now,order,repair,events:[],diagnosis:null,restored:false,checked:false};
}
export function awsBlindView(d){const c=incidents.find(x=>x.id===d.caseId);return {symptom:c.symptom,observation:d.events.some(e=>e.action==='observe')?c.observation:null,causes:d.order.map(i=>c.causes[i]),fixes:d.repair.map(i=>c.fixes[i])}}
export function awsBlindAction(d,action,index,now=Date.now()){
 const c=incidents.find(x=>x.id===d.caseId);if(!c||d.checked||d.events.length>=1000||!Number.isFinite(now)||now<d.start||now<(d.events.at(-1)?.at??d.start))return false;
 const log=(detail)=>d.events.push({action,at:now,detail});
 if(action==='observe'){log(c.observation);return true}
 if(action==='diagnose'&&!d.diagnosis&&d.events.some(e=>e.action==='observe')&&Number.isInteger(index)&&d.order[index]!==undefined){const i=d.order[index];d.diagnosis={correct:i===0,at:now,text:c.causes[i]};log(c.causes[i]);return true}
 if(action==='fix'&&d.diagnosis&&Number.isInteger(index)&&d.repair[index]!==undefined){const i=d.repair[index];d.restored=i===0;log(c.fixes[i]);return true}
 if(action==='check'&&d.diagnosis&&d.events.some(e=>e.action==='fix')){log(d.restored?'PASS: simulated health check':'FAIL: simulated health check');if(d.restored)d.checked=true;return true}
 return false
}
export function finishAWSBlind(d,now=Date.now()){
 if(!d.diagnosis||d.events.at(-1)?.action!=='check'||!Number.isFinite(now)||now<(d.events.at(-1)?.at??d.start))return null;
 const c=incidents.find(x=>x.id===d.caseId),sec=t=>Math.floor((t-d.start)/1000);
 return {topic:'AWS模擬障害',type:'障害対応',date:new Date(now).toISOString(),answer:d.events.map(e=>e.action+': '+e.detail).join('\n'),reason:d.diagnosis.text,question:c.symptom,seconds:sec(now),hints:0,pass:d.diagnosis.correct&&d.checked,environment:'オフライン模擬・AWS未操作',blind:{caseId:d.caseId,source:'simulation',first:d.first,diagnosisSeconds:d.diagnosis.correct?sec(d.diagnosis.at):null,recoverySeconds:d.checked?sec(d.events.at(-1).at):null,events:structuredClone(d.events)}};
}

// Replay imported fixture events instead of trusting claimed pass/timing fields.
function validateBlindEvidence(a){
 const b=a.blind,c=incidents.find(x=>x.id===b.caseId);
 if(a.type!=='障害対応'||a.hints!==0||!Number.isInteger(a.seconds)||!c||!b.events.length)throw Error('Invalid blind evidence');
 const end=Date.parse(a.date);let last=-Infinity,observed=false,diagnosis=null,fixed=null,recovered=null,checked=false;
 for(const e of b.events){
  if(checked||!Number.isInteger(e.at)||e.at<last||e.at>end||end-e.at>=(a.seconds+1)*1000)throw Error('Invalid event chronology');
  last=e.at;
  if(e.action==='observe'&&e.detail===c.observation)observed=true;
  else if(e.action==='diagnose'&&observed&&!diagnosis&&c.causes.includes(e.detail))diagnosis=e;
  else if(e.action==='fix'&&diagnosis&&c.fixes.includes(e.detail))fixed=e.detail===c.fixes[0];
  else if(e.action==='check'&&fixed!==null&&e.detail===(fixed?'PASS: simulated health check':'FAIL: simulated health check')){if(fixed){checked=true;recovered=e;}}
  else throw Error('Invalid event sequence');
 }
 if(!diagnosis||b.events.at(-1).action!=='check'||a.pass!==(diagnosis.detail===c.causes[0]&&checked))throw Error('Invalid claimed result');
 const consistent=(event,seconds)=>event?Number.isInteger(seconds)&&Math.abs((end-event.at)/1000-(a.seconds-seconds))<1:seconds===null;
 if(!consistent(diagnosis.detail===c.causes[0]?diagnosis:null,b.diagnosisSeconds)||!consistent(recovered,b.recoverySeconds))throw Error('Invalid claimed phase times');
}
