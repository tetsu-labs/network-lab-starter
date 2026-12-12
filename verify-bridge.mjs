// Runs the existing app checks once, then verifies the real export/import contract.
import {api} from './verify.mjs';
import {mergeFolio,validateEvidenceRows} from './apps/nw-career-desk/lib/folio.ts';
import assert from 'node:assert/strict';
const before=JSON.stringify(api.state);
const exported=api.careerBackup();
const r=mergeFolio([],exported);
validateEvidenceRows(r.evidence);
assert.equal(r.evidence.length,exported.items.length);
assert.equal(mergeFolio(r.evidence,exported).duplicate,exported.items.length);
assert(r.evidence.every(e=>e.verified===false));
assert.equal(JSON.stringify(api.state),before);
console.log('PASS: actual NETLAB export -> Career Desk import -> idempotent reimport; source records unchanged');
