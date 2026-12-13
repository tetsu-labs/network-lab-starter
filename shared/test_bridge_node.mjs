import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {makeRecord, validate, normalizeTime} from '../dist/evidence-bridge.js';

const py = JSON.parse(await fs.readFile('cross-python.json','utf8'));
await validate(py);
const source = py.records[0];
const roundtrip=await makeRecord(source.source,source.kind,source.summary,source.observed_at,source.payload,source.verification,source.evidence);
assert.equal(roundtrip.id,source.id,'Python-to-JS record digest must match');
assert.equal(normalizeTime('2026-12-13T10:00:00.123Z'),'2026-12-13T10:00:00.123+00:00');
const node = await makeRecord('netlab','training-result','VLAN 障害','2026-12-13T10:00:00.123Z',{passed:true,notes:'復旧確認'},'SIMULATED');
const bundle={schema:'tetsu.evidence.v1',records:[node]};
await validate(bundle);
await fs.writeFile('cross-node.json',JSON.stringify(bundle,null,2));
const mutated=structuredClone(bundle);
mutated.records[0].payload.passed=false;
await assert.rejects(validate(mutated),/hash mismatch/);
console.log('Python/Node evidence contract: PASS');
