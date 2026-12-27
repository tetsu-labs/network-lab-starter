import {labs,faults} from './terraform-data.js';
import {startBlind,stepBlind,finishBlind} from './aws-blind.js';
export function createTerraform(host,getState,save,notify,render,go,esc){
 let labId=1,blind=null,start=0;
 const env='ローカル模擬（Terraform未実行）';
 const opt=(items)=>items.map(v=>`<option>${esc(v)}</option>`).join('');
 function clear(){blind=null;start=0}
 function html(){
 const state=getState(),lab=labs.find(x=>x.id===labId),c=blind&&faults.find(x=>x.id===blind.caseId),observed=blind?.events.some(e=>e.action==='observe');
 const progress=labs.filter(l=>l.kind!=='simulation'&&state.attempts.some(a=>a.type==='Terraform実技'&&a.terraformLab===l.id&&a.pass)).length;
 return `<div class="title"><h1>Terraform実践訓練</h1><p>10 Lab · 実技合格の本人申告 ${progress}/9 · ローカルCLIとAWS実環境を分離。ブラウザーからTerraform/AWSを実行しません。</p></div>
 <div class="card"><label for="tf-lab">Labを選択</label><select id="tf-lab">${labs.map(l=>`<option value="${l.id}" ${l.id===labId?'selected':''}>${l.id}. ${esc(l.title)}（${l.kind==='local'?'ローカル':l.kind==='aws'?'AWS専用環境':'模擬'}）</option>`).join('')}</select>
 <h2>${esc(lab.title)}</h2><p>${lab.kind==='aws'?'AWSへの実操作は専用アカウント・費用・権限・削除対象を確認してから。NETLABからの自動実行はありません。':lab.kind==='local'?'専用の空ディレクトリで実行。AWS接続不要。Terraform 1.10以降。':'ブラウザー内の判断訓練。実CLIではありません。'}</p>
 <ol>${lab.steps.map(s=>`<li>${esc(s)}</li>`).join('')}</ol><h3>受入条件</h3><ul>${lab.accept.map(s=>`<li>${esc(s)}</li>`).join('')}</ul>
 ${Object.entries(lab.files).map(([path,code],i)=>`<details><summary>${esc(path)}</summary><button data-tf-download="${i}">ファイルを保存</button><pre style="overflow:auto;white-space:pre-wrap">${esc(code)}</pre></details>`).join('')}
 ${lab.kind!=='simulation'?`<h3>実技・証跡（本人申告）</h3><button id="tf-start" ${start?'disabled':''}>${start?'計測中':'計測開始'}</button><form id="tf-record"><label>検証環境</label><select name="environment">${opt([lab.kind==='local'?'ローカルCLI（本人申告）':'AWS実環境（本人申告）','構文検証のみ（本人申告）'])}</select><label>実際の操作・出力（秘密情報、state、plan原本を含めない）</label><textarea name="answer" required maxlength="12000"></textarea><label>原因・判断根拠</label><textarea name="reason" required maxlength="4000"></textarea><label>受入確認結果（期待値と実測値）</label><textarea name="restore" required maxlength="4000"></textarea><label>切り戻し・削除確認または未解決事項</label><textarea name="postmortem" required maxlength="4000"></textarea><label>証跡URL（任意）</label><input name="evidence" type="url"><label>ヒント使用回数</label><input name="hints" type="number" min="0" step="1" value="0" required><label>判定（全受入条件を確認した場合のみ合格）</label><select name="pass"><option value="false">未完了・要復習</option><option value="true">実技合格（本人申告）</option></select><button type="submit">既存履歴に保存</button></form>`:''}</div>
 <div class="card"><h2>ブラインド障害試験（模擬・5件）</h2><p>原因と修正を各1回確定。初見履歴・操作ログ・原因特定秒・復旧秒を既存AWS履歴へ区別して保存。</p>
 ${!blind?'<button id="tf-blind-start">ランダム障害開始</button>':`<h3>${esc(c.symptom)}</h3><p>${blind.first?'履歴上未出題':'復習'}</p>${!observed?'<button id="tf-observe">観測ログ</button>':`<pre>${esc(c.observation)}</pre>`}${observed&&blind.cause===null?`<label>原因</label><select id="tf-value">${opt(faults.map(f=>f.cause).sort())}</select><button id="tf-diagnose">原因確定</button>`:''}${blind.cause!==null&&blind.fix===null?`<label>修正</label><select id="tf-value">${opt(faults.map(f=>f.fix).sort())}</select><button id="tf-repair">修正確定</button>`:''}${blind.fix!==null?'<button id="tf-verify">確認・採点・保存</button>':''}<button id="tf-abandon">中断（成績なし）</button>`}</div>`;
 }
 function bind(root){
 const $=s=>root.querySelector(s),state=getState(),lab=labs.find(x=>x.id===labId);
 $('#tf-lab').onchange=e=>{if(start&&!confirm('未保存の実技記録を破棄しますか？')){e.target.value=labId;return}labId=Number(e.target.value);start=0;render()};
 root.querySelectorAll('[data-tf-download]').forEach(b=>b.onclick=()=>{const [path,code]=Object.entries(lab.files)[Number(b.dataset.tfDownload)];const url=URL.createObjectURL(new Blob([code],{type:'text/plain'}));const a=document.createElement('a');a.href=url;a.download=path.split('/').at(-1);a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
 function record(a){a.id=crypto.randomUUID();state.attempts.push(a);if(!save()){state.attempts.pop();host.records=host.records.filter(r=>r.id!=='aws-'+a.id);notify('保存失敗。再試行してください');return false}return true}
 if($('#tf-start'))$('#tf-start').onclick=()=>{if(blind)return notify('模擬試験を終了してから実技を開始してください');start=Date.now();$('#tf-start').disabled=true;$('#tf-start').textContent='計測中'};
 if($('#tf-record'))$('#tf-record').onsubmit=e=>{e.preventDefault();if(!start)return notify('計測を開始してください');const f=Object.fromEntries(new FormData(e.target));if(['answer','reason','restore','postmortem'].some(k=>!f[k].trim()))return notify('全ての証跡欄を入力してください');if(f.pass==='true'&&f.environment==='構文検証のみ（本人申告）')return notify('構文検証のみでは実技合格にできません');const a={...f,type:'Terraform実技',topic:'Terraform Lab '+lab.id,terraformLab:lab.id,question:lab.title,date:new Date().toISOString(),seconds:Math.round((Date.now()-start)/1000),pass:f.pass==='true',hints:Number(f.hints)};if(record(a)){start=0;notify('本人申告の実技記録を保存しました');go('訓練・証跡履歴')}};
 if($('#tf-blind-start'))$('#tf-blind-start').onclick=()=>{if(start)return notify('実技を保存または他のLabへ移動してから試験してください');const old=state.terraformSeen;blind=startBlind(state.attempts,Date.now(),Math.random,old||[],faults);state.terraformSeen=[...new Set([...(old||[]),blind.caseId])];if(!save()){state.terraformSeen=old;blind=null;return notify('出題履歴の保存失敗')}render()};
 if($('#tf-abandon'))$('#tf-abandon').onclick=()=>{blind=null;render()};
 for(const action of ['observe','diagnose','repair','verify'])if($('#tf-'+action))$('#tf-'+action).onclick=()=>{try{stepBlind(blind,action,$('#tf-value')?.value,Date.now(),faults);if(action==='verify'){const a=finishBlind(blind,Date.now(),faults,'Terraform模擬',env);if(record(a)){blind=null;notify(a.pass?'模擬合格':'模擬不合格');go('訓練・証跡履歴')}else{blind.done=false;blind.events.pop()}}else render()}catch(e){notify(e.message)}};
 }
 return {html,bind,clear};
}
