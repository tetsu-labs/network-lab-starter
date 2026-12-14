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
