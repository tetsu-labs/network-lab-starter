import {assertSafeTree,parseBackup} from './backup-security.js';
// InfraDoctor output remains observation evidence; it never changes exam scores.
const object=x=>x&&typeof x==='object'&&!Array.isArray(x);
const str=x=>typeof x==='string'&&x.length<=40000;
export function validateDiagnostic(raw){
 assertSafeTree(raw);
 if(!object(raw))throw Error('InfraDoctorのJSONを選択してください');
 if(raw.source==='live-local'){
  if(!str(raw.target)||!Number.isInteger(raw.port)||raw.port<1||raw.port>65535||!str(raw.platform)||!str(raw.guidance))throw Error('ローカル診断の項目が不正です');
  for(const k of ['interfaces','routes','dns','tcp'])if(!object(raw[k])||!['OK','FAIL','UNKNOWN'].includes(raw[k].status))throw Error('診断状態が不正です');
 }else if(raw.source==='imported-log'){
  if(raw.schema_version!==1||!Array.isArray(raw.events)||raw.events.length>1000||raw.event_count!==raw.events.length)throw Error('ログ報告書の形式が不正です');
  for(const e of raw.events)if(!object(e)||!['timestamp','host','severity','message','category','guidance'].every(k=>str(e[k]))||!['INFO','WARNING','CRITICAL'].includes(e.severity)||e.status!=='UNVERIFIED'||!(e.diagnostic_command===null||str(e.diagnostic_command))||!Number.isFinite(Date.parse(e.timestamp)))throw Error('ログの項目・未検証状態を確認してください');
 }else throw Error('InfraDoctorのdiagnoseまたはlogs出力を選択してください');
 if(JSON.stringify(raw).length>500000)throw Error('1件500KB以下にしてください');
 return raw;
}
function canonical(x){if(Array.isArray(x))return '['+x.map(canonical).join(',')+']';if(object(x))return '{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canonical(x[k])).join(',')+'}';return JSON.stringify(x)}
export function validateDiagnostics(rows){if(rows===undefined)return [];if(!Array.isArray(rows)||rows.length>200)throw Error('診断ログは200件以下です');const ids=new Set();for(const r of rows){if(!object(r)||!/^diag-[a-f0-9]{64}$/.test(r.id)||ids.has(r.id)||typeof r.receivedAt!=='string'||typeof r.recordId!=='string')throw Error('診断ログの管理情報が不正です');ids.add(r.id);validateDiagnostic(r.raw)}return rows}
export function mergeDiagnostics(existing=[],incoming=[]){validateDiagnostics(existing);validateDiagnostics(incoming);const next=structuredClone(existing);for(const row of incoming){const old=next.find(x=>x.id===row.id);if(!old)next.push(structuredClone(row));else if(canonical(old.raw)!==canonical(row.raw))throw Error('同じ診断IDの内容が競合しています')}validateDiagnostics(next);return next}
export async function prepareDiagnostic(existing,raw){validateDiagnostic(raw);const bytes=new TextEncoder().encode(canonical(raw));const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');return mergeDiagnostics(existing,[{id:'diag-'+hash,receivedAt:new Date().toISOString(),recordId:'',raw:structuredClone(raw)}])}
export function relatedLabs(raw,labs){const categories=new Set((raw.events||[]).map(e=>e.category));return labs.filter(l=>categories.has('OSPF_NEIGHBOR_DOWN')&&l.cat==='OSPF'||categories.has('INTERFACE_DOWN')&&['VLAN','STP','経路冗長化'].includes(l.cat))}
export function createDiagnostics(state,save,toast,{esc,labs,download,openLab}){
 function shell(){return `<section><span class="eyebrow">INFRADOCTOR / OBSERVATIONS</span><h1>診断ログ</h1><p>ローカルで採取したDNS・TCP・IF・経路、またはJSONLから生成した切り分け候補を保存します。原因・復旧の確定や合格数への加算は行いません。</p><section class="panel"><h2>InfraDoctorと接続する</h2><p>network-lab-starterのローカルコピーで、所有・管理する対象を指定して実行します。JSONは個人のローカル保存用です。</p><pre class="exportpreview">python apps/infra-doctor/doctor.py diagnose localhost --port 443 --out diagnosis.json\npython apps/infra-doctor/doctor.py logs events.jsonl --out triage.json</pre><label>出力JSONを選択<input id="diagnostic-import" type="file" accept=".json,application/json"></label><p>ブラウザー保存です。NETLABの全体バックアップ・成果物ZIPにも含めます。ネットワーク機器の設定は変更しません。</p></section><div id="diagnostic-list"></div></section>`}
 function render(root){const rows=state.diagnostics||[];root.querySelector('#diagnostic-list').innerHTML=[...rows].reverse().map(row=>{const raw=row.raw;return `<article class="panel"><h2>${esc(raw.target||'インポートログ '+raw.event_count+'件')}</h2><p>${esc(raw.source)} / ${esc(row.receivedAt)} / 原因・復旧は未検証</p>${raw.source==='live-local'?`<p>DNS: ${esc(raw.dns.status)} / TCP: ${esc(raw.tcp.status)}</p>`:`<ul>${raw.events.map(e=>`<li>${esc(e.host)}: ${esc(e.category)} — ${esc(e.message)}<pre>${esc(e.diagnostic_command||'手動調査')}</pre><p>${esc(e.guidance)}</p></li>`).join('')}</ul>`}<details><summary>保存した原JSONを確認</summary><pre class="exportpreview">${esc(JSON.stringify(raw,null,2))}</pre></details><label>関連する既存実技記録<select data-diagnostic-link="${row.id}"><option value="">紐づけなし</option>${state.records.filter(r=>!r.aws).map(r=>`<option value="${esc(r.id)}" ${r.id===row.recordId?'selected':''}>${esc(r.labId+' '+r.title)}</option>`).join('')}</select></label><div class="actions">${relatedLabs(raw,labs).map(l=>`<button class="btn" data-diagnostic-lab="${esc(l.id)}">${esc(l.cat)}の既存課題を開く</button>`).join('')}<button class="btn" data-diagnostic-export="${row.id}">原JSONを保存</button><button class="btn" data-diagnostic-delete="${row.id}">この診断を削除</button></div></article>`}).join('')||'<section class="panel">診断ログはまだありません。</section>';
 root.querySelectorAll('[data-diagnostic-lab]').forEach(el=>el.onclick=()=>openLab(el.dataset.diagnosticLab));
 root.querySelectorAll('[data-diagnostic-link]').forEach(el=>el.onchange=()=>{const r=state.diagnostics.find(x=>x.id===el.dataset.diagnosticLink),before=r.recordId;r.recordId=el.value;if(!save())r.recordId=before});
 root.querySelectorAll('[data-diagnostic-export]').forEach(el=>el.onclick=()=>download(el.dataset.diagnosticExport+'.json',JSON.stringify(rows.find(x=>x.id===el.dataset.diagnosticExport).raw,null,2),'application/json'));
 root.querySelectorAll('[data-diagnostic-delete]').forEach(el=>el.onclick=()=>{if(!confirm('この診断ログを削除しますか？実技記録は保持します。'))return;const before=state.diagnostics;state.diagnostics=rows.filter(x=>x.id!==el.dataset.diagnosticDelete);if(!save())state.diagnostics=before;render(root)});
 }
 function mount(root){render(root);root.querySelector('#diagnostic-import').onchange=async e=>{try{const f=e.target.files[0];if(!f)return;if(f.size>500000)throw Error('1件500KB以下にしてください');const before=state.diagnostics;const next=await prepareDiagnostic(before||[],parseBackup(await f.text()));state.diagnostics=next;if(!save()){state.diagnostics=before;throw Error('保存できません。既存ログは保持しました')}render(root);toast('診断ログを保存しました。原因・復旧の確認は別途必要です。')}catch(err){toast(err.message)}e.target.value=''}}
 return {shell,mount};
}
