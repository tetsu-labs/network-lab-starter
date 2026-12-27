// Local, deterministic scenario model. No AWS API calls or live validation.
export const cases=[
 {id:'iam',topic:'IAM',symptom:'アプリの GetObject のみ AccessDenied。',observation:'対象バケットのキーに対する s3:GetObject の許可がない。暗号化・ネットワークは正常。',cause:'ロールの権限不足',fix:'対象キーに限定した s3:GetObject 許可'},
 {id:'sg',topic:'VPC',symptom:'WebからDBへ接続できない。DBは稼働中。',observation:'DBのSGにWebのSGからTCP 5432の受信許可がない。経路・NACLは正常。',cause:'DBのSG受信ルール不足',fix:'WebのSGからTCP 5432のみ許可'},
 {id:'route',topic:'VPC',symptom:'プライベートサブネットから外部HTTPS接続不可。',observation:'NAT GatewayはAvailable。プライベート側の0.0.0.0/0経路がない。',cause:'デフォルトルート欠落',fix:'プライベートRTのデフォルトルートをNATへ設定'},
 {id:'lambda',topic:'Lambda',symptom:'ピーク時に呼び出しが429で失敗。',observation:'Throttles増加。予約同時実行数に到達。アカウント余裕・下流容量あり。',cause:'予約同時実行数上限',fix:'下流容量に合わせ予約同時実行数を増やす'}
];
export function startBlind(attempts,now=Date.now(),random=Math.random,started=[],pool=cases){
 const seen=new Set([...started,...attempts.filter(x=>x.type===(pool===cases?"障害模擬":"Terraform模擬")).map(x=>x.blind?.caseId)]);
 const fresh=pool.filter(c=>!seen.has(c.id)),available=fresh.length?fresh:pool;
 return {caseId:available[Math.floor(random()*available.length)].id,first:!!fresh.length,start:now,events:[],cause:null,fix:null};
}
export function stepBlind(d,action,value='',now=Date.now(),pool=cases){
 const c=pool.find(x=>x.id===d.caseId);if(!c||d.done||now<d.start)throw Error('Invalid session');
 const ms=now-d.start;if(!Number.isFinite(ms)||d.events.some(e=>e.ms>ms))throw Error('Invalid clock');
 if(action==='observe'&&!d.events.some(e=>e.action==='observe')&&d.cause===null){d.events.push({action,ms,output:c.observation});return}
 if(action==='diagnose'&&d.cause===null&&d.events.some(e=>e.action==='observe')&&pool.some(x=>x.cause===value)){d.cause=value;d.events.push({action,ms,value});return}
 if(action==='repair'&&d.cause!==null&&d.fix===null&&pool.some(x=>x.fix===value)){d.fix=value;d.events.push({action,ms,value});return}
 if(action==='verify'&&d.fix!==null){d.done=true;d.events.push({action,ms,output:d.fix===c.fix?'PASS（模擬）':'FAIL（模擬）'});return}
 throw Error('Invalid action order');
}
export function finishBlind(d,now=Date.now(),pool=cases,type="障害模擬",environment="ローカル模擬（AWS未接続）"){
 if(!d.done)throw Error('Verification required');
 const c=pool.find(x=>x.id===d.caseId),diagnosis=d.cause===c.cause,restored=d.fix===c.fix;
 const ds=d.events.find(e=>e.action==='diagnose').ms,rs=d.events.find(e=>e.action==='verify').ms;
 return {type,topic:c.topic,date:new Date(now).toISOString(),question:c.symptom,answer:d.fix,reason:d.cause,pass:diagnosis&&restored,seconds:Math.round(rs/1000),hints:0,environment,blind:{caseId:c.id,first:d.first,diagnosisSeconds:diagnosis?Math.round(ds/1000):null,recoverySeconds:restored?Math.round(rs/1000):null,events:structuredClone(d.events)}};
}

// Recompute every imported simulated result from the original fixture and action sequence.
export function validateBlindRecord(a,pool=cases,type="障害模擬",environment="ローカル模擬（AWS未接続）"){
 const b=a.blind,c=pool.find(x=>x.id===b?.caseId);
 if(!c||typeof b.first!=='boolean'||!Array.isArray(b.events)||b.events.length!==4||a.hints!==0)throw Error('模擬記録の形式が不正です');
 const session={caseId:c.id,first:b.first,start:0,events:[],cause:null,fix:null};
 for(const [i,e] of b.events.entries()){
  if(!e||e.action!==['observe','diagnose','repair','verify'][i]||!Number.isInteger(e.ms)||e.ms<0)throw Error('不正な操作ログ');
  stepBlind(session,e.action,e.value??'',e.ms,pool);
  const replay=session.events.at(-1);
  if(replay.output!==e.output||replay.value!==e.value)throw Error('操作ログの内容が不一致です');
 }
 const computed=finishBlind(session,0,pool,type,environment);
 if(a.type!==type||a.environment!==environment||a.pass!==computed.pass||a.seconds!==computed.seconds||b.diagnosisSeconds!==computed.blind.diagnosisSeconds||b.recoverySeconds!==computed.blind.recoverySeconds||a.topic!==computed.topic||a.question!==computed.question||a.answer!==computed.answer||a.reason!==computed.reason)throw Error('模擬採点の記録が不一致です');
 return true;
}
