// Local, deterministic scenario model. No AWS API calls or live validation.
export const cases=[
 {id:'iam',topic:'IAM',symptom:'アプリの GetObject のみ AccessDenied。',observation:'対象バケットのキーに対する s3:GetObject の許可がない。暗号化・ネットワークは正常。',cause:'ロールの権限不足',fix:'対象キーに限定した s3:GetObject 許可'},
 {id:'sg',topic:'VPC',symptom:'WebからDBへ接続できない。DBは稼働中。',observation:'DBのSGにWebのSGからTCP 5432の受信許可がない。経路・NACLは正常。',cause:'DBのSG受信ルール不足',fix:'WebのSGからTCP 5432のみ許可'},
 {id:'route',topic:'VPC',symptom:'プライベートサブネットから外部HTTPS接続不可。',observation:'NAT GatewayはAvailable。プライベート側の0.0.0.0/0経路がない。',cause:'デフォルトルート欠落',fix:'プライベートRTのデフォルトルートをNATへ設定'},
 {id:'lambda',topic:'Lambda',symptom:'ピーク時に呼び出しが429で失敗。',observation:'Throttles増加。予約同時実行数に到達。アカウント余裕・下流容量あり。',cause:'予約同時実行数上限',fix:'下流容量に合わせ予約同時実行数を増やす'}
];
export function startBlind(attempts,now=Date.now(),random=Math.random){
 const seen=new Set(attempts.filter(x=>x.type==='障害模擬').map(x=>x.blind?.caseId));
 const fresh=cases.filter(c=>!seen.has(c.id)),pool=fresh.length?fresh:cases;
 return {caseId:pool[Math.floor(random()*pool.length)].id,first:!!fresh.length,start:now,events:[],cause:null,fix:null};
}
export function stepBlind(d,action,value='',now=Date.now()){
 const c=cases.find(x=>x.id===d.caseId);if(!c||d.done||now<d.start)throw Error('Invalid session');
 const ms=now-d.start;if(!Number.isFinite(ms)||d.events.some(e=>e.ms>ms))throw Error('Invalid clock');
 if(action==='observe'&&!d.events.some(e=>e.action==='observe')&&d.cause===null){d.events.push({action,ms,output:c.observation});return}
 if(action==='diagnose'&&d.cause===null&&d.events.some(e=>e.action==='observe')&&cases.some(x=>x.cause===value)){d.cause=value;d.events.push({action,ms,value});return}
 if(action==='repair'&&d.cause!==null&&d.fix===null&&cases.some(x=>x.fix===value)){d.fix=value;d.events.push({action,ms,value});return}
 if(action==='verify'&&d.fix!==null){d.done=true;d.events.push({action,ms,output:d.fix===c.fix?'PASS（模擬）':'FAIL（模擬）'});return}
 throw Error('Invalid action order');
}
export function finishBlind(d,now=Date.now()){
 if(!d.done)throw Error('Verification required');
 const c=cases.find(x=>x.id===d.caseId),diagnosis=d.cause===c.cause,restored=d.fix===c.fix;
 const ds=d.events.find(e=>e.action==='diagnose').ms,rs=d.events.find(e=>e.action==='verify').ms;
 return {type:'障害模擬',topic:c.topic,date:new Date(now).toISOString(),question:c.symptom,answer:d.fix,reason:d.cause,pass:diagnosis&&restored,seconds:Math.round(rs/1000),hints:0,environment:'ローカル模擬（AWS未接続）',blind:{caseId:c.id,first:d.first,diagnosisSeconds:diagnosis?Math.round(ds/1000):null,recoverySeconds:restored?Math.round(rs/1000):null,events:structuredClone(d.events)}};
}
