// Uniform Fisher–Yates permutation; does not generate new incident content.
export function shuffledIncidentIds(labs, random=Math.random){
  const ids=labs.map(l=>l.id);
  if(new Set(ids).size!==ids.length)throw new Error('Duplicate incident ID');
  for(let i=ids.length-1;i>0;i--){
    const r=random();
    if(!Number.isFinite(r)||r<0||r>=1)throw new RangeError('Invalid random value');
    const j=Math.floor(r*(i+1));
    [ids[i],ids[j]]=[ids[j],ids[i]];
  }
  return ids;
}


// Milestones are local training observations, not trusted external attestations.
export function milestone(d, kind, ok, now=Date.now(), detail=''){
  if(!Number.isFinite(now)||now<d.start)return;
  d.events??=[];
  if(d.events.length&&now-d.start<d.events.at(-1).elapsedMs)return;
  d.events.push({kind,ok:!!ok,elapsedMs:now-d.start,detail});
  if(ok&&kind==='diagnosis'&&!d.applied&&d.diagnosisMs==null)d.diagnosisMs=now-d.start;
  if(ok&&kind==='recovery'&&d.recoveryMs==null)d.recoveryMs=now-d.start;
}
export function timingSummary(d){
  const seconds=v=>Number.isFinite(v)&&v>=0?Math.round(v/1000):null;
  return {diagnosisSeconds:seconds(d.diagnosisMs),recoverySeconds:seconds(d.recoveryMs)};
}
export function timingText(d){
  const t=timingSummary(d),show=v=>v==null?'未計測':v+'秒';
  return '原因特定: '+show(t.diagnosisSeconds)+' / 復旧確認: '+show(t.recoverySeconds);
}
