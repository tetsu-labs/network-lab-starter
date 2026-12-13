/* Optional evidence interchange; leaves netlab.v1 unchanged. */
const SCHEMA = 'tetsu.evidence.v1';
const STORAGE = 'netlab.bridge.v1';
const MAX_BYTES = 5_000_000;
const MAX_ROWS = 2000;
const statuses = new Set(['SIMULATED','SELF_REPORTED','LIVE_OBSERVED','EXTERNALLY_REVIEWED']);
function canonical(v) {
  if (Array.isArray(v)) return '[' + v.map(canonical).join(',') + ']';
  if (v && typeof v === 'object') return '{' + Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+canonical(v[k])).join(',') + '}';
  return JSON.stringify(v);
}
async function digest(data) {
  const bytes = new TextEncoder().encode(canonical(data));
  const hash = await crypto.subtle.digest('SHA-256',bytes);
  return [...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('');
}
function normalizeTime(value) {
  if (!value || !/(Z|[+-]\d\d:\d\d)$/.test(value)) throw Error('Timezone-aware timestamp required');
  const ms=Date.parse(value); if(!Number.isFinite(ms)) throw Error('Invalid timestamp');
  return new Date(ms).toISOString().replace('.000Z','+00:00').replace('Z','+00:00');
}
async function makeRecord(source,kind,summary,observed_at,payload,verification,evidence=[]) {
  const data={source,kind,summary,observed_at:normalizeTime(observed_at),verification,evidence,payload};
  return {id:await digest(data),...data};
}
async function validate(value) {
  if(value?.schema!==SCHEMA || !Array.isArray(value.records) || value.records.length>MAX_ROWS) throw Error('Invalid interchange format');
  const seen=new Set();
  for(const r of value.records) {
    if(!['netlab','infra-doctor'].includes(r.source)||!statuses.has(r.verification)||!r.kind||!r.summary||!r.payload||Array.isArray(r.payload)||!Array.isArray(r.evidence)||r.evidence.some(x=>typeof x!=='string')) throw Error('Invalid evidence record');
    const {id,...rest}=r;
    if(id!==await digest(rest)||seen.has(id)) throw Error('Evidence hash mismatch or duplicate');
    seen.add(id);
  }
  return value;
}
function legacy() {
  try {return JSON.parse(localStorage.getItem('netlab.v1')||'{}').records||[];} catch{return [];}
}
async function exportNetlab() {
  const rows=legacy(),out=[];
  for(const r of rows.slice(0,MAX_ROWS)) {
    // Exports of training history are not independently validated live evidence.
    const at=r.timestamp||r.date||r.createdAt||new Date().toISOString();
    out.push(await makeRecord('netlab','training-result',String(r.labId||r.title||'NETLAB exercise'),
      at,r,'SIMULATED'));
  }
  return {schema:SCHEMA,records:out};
}
function download(name,text) {
  const url=URL.createObjectURL(new Blob([text],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download=name;a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function render() {
  const host=document.querySelector('#evidence-bridge-status');if(!host)return;
  let saved={records:[]};try{saved=JSON.parse(localStorage.getItem(STORAGE))||saved;}catch{}
  host.textContent='取り込み済み外部診断: '+(saved.records||[]).length+'件（既存の演習履歴とは別保存）';
}
document.addEventListener('DOMContentLoaded',()=>{
  const section=document.createElement('section');
  section.style.cssText='padding:12px;margin:12px;border:1px solid #607080;border-radius:8px;font-size:13px';
  section.innerHTML='<strong>InfraDoctor ⇄ NETLAB 証跡連携</strong><p id="evidence-bridge-status"></p><button id="evidence-export" type="button">NETLAB履歴を共通JSONで出力</button> <label>InfraDoctor JSONを取り込む <input id="evidence-import" type="file" accept=".json,application/json"></label><p id="evidence-error" role="status"></p>';
  document.querySelector('.shell')?.append(section);render();
  const info=section.querySelector('#evidence-error');
  section.querySelector('#evidence-export').addEventListener('click',async()=>{
    try{download('netlab-evidence-v1.json',JSON.stringify(await exportNetlab(),null,2));info.textContent='エクスポートしました';}
    catch(e){info.textContent=e.message;}
  });
  section.querySelector('#evidence-import').addEventListener('change',async e=>{
    try{
      const file=e.target.files?.[0];if(!file)return;
      if(file.size>MAX_BYTES)throw Error('File too large');
      const incoming=await validate(JSON.parse(await file.text()));
      if(incoming.records.some(r=>r.source!=='infra-doctor'))throw Error('Only InfraDoctor evidence can be imported');
      let old={schema:SCHEMA,records:[]};
      try{old=JSON.parse(localStorage.getItem(STORAGE))||old;}catch{}
      await validate(old);
      const byId=new Map([...old.records,...incoming.records].map(r=>[r.id,r]));
      const result=await validate({schema:SCHEMA,records:[...byId.values()]});
      localStorage.setItem(STORAGE,JSON.stringify(result));render();info.textContent='診断記録を取り込みました（元のNETLAB履歴は変更なし）';
    }catch(err){info.textContent='取込失敗: '+err.message;}
    e.target.value='';
  });
});
