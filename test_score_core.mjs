// Fast, dependency-free checks for the actual userscript's local score functions.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('./af3-auto-submitter.user.js', import.meta.url), 'utf8');
const start = source.indexOf('    // --- Local score extraction:');
const end = source.indexOf('    // --- End local score extraction.', start);
assert(start > 0 && end > start, 'Score module boundaries changed');
let now = 0, timerYields = 0;
const context = vm.createContext({
  Blob, TextDecoder, Uint8Array, Uint32Array, DataView, ArrayBuffer, ReadableStream,
  document: { hidden: false },
  performance: {now: () => now},
  downloadState: { stop: false },
  makeStoppedError: () => Object.assign(Error('stopped'), { isUserStop: true }),
  isUserStopError: error => !!error?.isUserStop,
  sleep: () => { timerYields++; return new Promise(setImmediate); },
  t: (key, vars = {}) => key + ': ' + JSON.stringify(vars),
});
vm.runInContext(source.slice(start, end) + '\nglobalThis.core = {scoreRound,scoreCsv,scoreStructure,scoreOutputs,scoreBest,scoreCheck,scoreCrc,scoreZipReader,scoreReadJson,SCORE_READ_WINDOW};', context);
const c = context.core;
const stored = new Uint8Array(2 * 1024 * 1024 + 5);
assert.equal(await c.scoreCrc(stored), 0x9087e138, 'CRC32 across block boundaries');
assert.equal(timerYields, 1, 'Repeated CRC blocks within one time slice should share a single fallback timer');
for (const [value, digits, expected] of [[1.125, 2, 1.12], [1.375, 2, 1.38], [2.675, 2, 2.67],
  [-1.125, 2, -1.12], [0.00005, 4, 0.0001], [0.10005, 4, 0.1001], [0, 4, 0]]) {
  assert.equal(c.scoreRound(value, digits), expected, `Python-compatible round(${value}, ${digits})`);
}
assert.equal(c.scoreRound(null), '');
assert.throws(() => c.scoreRound(Infinity), /scoreInvalidData/);
assert.throws(() => c.scoreRound('0.5'), /scoreInvalidData/);
const stats = await c.scoreStructure({pae: [[0,1,2],[3,0,4],[5,6,0]], token_chain_ids: ['A','B','C'], atom_plddts: [90,80,70]});
assert.equal(stats.pae_inter_mean, 3.5);
assert.equal(stats.pae_inter_min, 1);
assert.equal(stats.plddt_mean, 80);
assert.equal(stats.n_tokens, 3);
const monomer = await c.scoreStructure({pae: [[0,1],[1,0]], token_chain_ids: ['A','A'], atom_plddts: [90,80]});
assert.equal(monomer.pae_inter_min, '');
assert.equal(monomer.pae_inter_mean, '');
assert.equal(timerYields, 1, 'Short computations within the same time slice should not start new timers');
await assert.rejects(c.scoreStructure({pae: [[1,2],[1]], token_chain_ids: ['A','B']}), /scoreInvalidData/);
assert.equal(c.scoreCsv([{job:'a,"b\nc', score:-1.25, clash:true, empty:null}], ['job','score','clash','empty']),
  '﻿job,score,clash,empty\r\n"a,""b\nc",-1.25,True,\r\n');
assert(c.scoreCsv([{job:'=SUM(1,2)'}], ['job']).includes("'=SUM(1,2)"));
assert(c.scoreCsv([{job:'\tformula'}], ['job']).includes("'\tformula"));
function row(job, score, extra = {}) {
  return {job,job_name:job,model:0,ranking_score:score,source_zip:'one.zip',n_chains:2,chain_ids:'A;B',
    long_peptide:'ACDE',short_peptide:'FGH',long_peptide_len:4,short_peptide_len:3,_sequences:'["ACDE","FGH"]',...extra};
}
const first = row('first', .9), second = row('first', .9, {model:1});
assert.equal(c.scoreBest([first, second]).get('first'), first, 'Tie must preserve first model');
const manifest = {batches:[{jobs:[{name:'wanted',header:'原始标题'},{name:'missing',header:'Missing'}]}]};
const rows = [row('outside', .99), row('wanted', .8), row('wanted', .95, {model:1}), row('outside', .75, {model:1})];
const report = c.scoreOutputs([{name:'one.zip',rows,pairs:[]}], manifest);
assert.equal(report.jobs, 2); assert.equal(report.models, 4); assert.equal(report.missing, 1);
const merged = report.outputs.find(output => output.name === 'all_scores.csv').text;
assert(merged.indexOf('原始标题,yes,wanted') < merged.indexOf(',no,outside'), 'Manifest order must precede extra results');
assert(report.outputs.some(output => output.name === 'all_scores_missing.csv' && output.text.includes('Missing')));
const single = row('solo', .9, {n_chains:1,chain_ids:'A',short_peptide:'',short_peptide_len:0,chain_iptm_A:null});
const triple = row('tri', .8, {n_chains:3,chain_ids:'A;B;C',chain_iptm_C:.4,pair_iptm_A_C:.5,pair_iptm_C_A:.6});
const multi = c.scoreOutputs([{name:'many.zip',rows:[single,triple],pairs:[]}],{batches:[{jobs:[]}]});
assert(multi.outputs[0].text.includes('chain_iptm_C') && multi.outputs[0].text.includes('pair_iptm_C_A'));
assert.throws(() => c.scoreOutputs([{name:'bad.zip',rows:[row('same',.8),row('same',.9,{_sequences:'["ACDE","FGH","DIFFERENT"]'})],pairs:[]}], manifest), /scoreAmbiguous/);
assert.throws(() => c.scoreOutputs([{name:'a.zip',rows:[row('x',.8,{job_name:'wanted'}),row('y',.9,{job_name:'wanted'})],pairs:[]}], manifest), /scoreAmbiguous/);
assert.throws(() => c.scoreOutputs([{name:'ONE.zip',rows:[first],pairs:[]},{name:'one.ZIP',rows:[first],pairs:[]}], manifest), /scoreOutputConflict/);
const standalone = c.scoreOutputs([{name:'standalone.zip',rows:[row('independent',.8)],pairs:[]}]);
assert.equal(standalone.missing, null, 'Absent manifest must not imply zero missing jobs');
assert(standalone.outputs.find(output=>output.name==='all_scores.csv').text.includes('independent'), 'Standalone scores were discarded');
assert.equal(standalone.outputs.find(output=>output.name==='all_scores_missing.csv').text.trim().split(String.fromCharCode(13,10)).length, 1);
const noMissing = c.scoreOutputs([{name:'one.zip',rows:[row('wanted',.8)],pairs:[]}],{batches:[{jobs:[{name:'wanted',header:'wanted'}]}]});
assert.equal(noMissing.outputs.at(-1).text,'﻿fasta_header,norm_key,n_jobs_found,n_fasta_copies\r\n', 'Empty missing table must replace stale findings');
// A stored JSON larger than a window, with a local extra field and a header
// crossing the first window. Verify the actual reads as well as the parsed bytes.
{
  const windowSize = c.SCORE_READ_WINDOW;
  const name = 'test_full_data_0.json', nameBytes = new TextEncoder().encode(name);
  const extra = new Uint8Array([0xfe, 0xca, 2, 0, 12, 34]);
  const header = new Uint8Array(30), view = new DataView(header.buffer);
  const payload = new Uint8Array(windowSize + 257).fill(32);
  payload.set(new TextEncoder().encode('{"value":'));
  payload.set(new TextEncoder().encode('123}'), payload.length - 4);
  const crc = await c.scoreCrc(payload);
  view.setUint32(0, 0x04034b50, true);
  view.setUint32(14, crc, true);
  view.setUint32(18, payload.length, true);
  view.setUint32(22, payload.length, true);
  view.setUint16(26, nameBytes.length, true);
  view.setUint16(28, extra.length, true);
  const offset = 15;
  const file = new Blob([new Uint8Array(offset), header, nameBytes, extra, payload]);
  const timing = { reads: 0, readMs: 0, inflateMs: 0, jsonMs: 0 };
  const read = c.scoreZipReader(file, timing);
  await read(0, 30);
  const entry = { name, nameBytes, start: offset, limit: file.size, crc, flags: 0, method: 0,
    compressed: payload.length, length: payload.length };
  const result = await c.scoreReadJson(file, entry, read, timing);
  assert.equal(result.value, 123, 'Lost JSON bytes at a window boundary');
  assert.equal(timing.reads, 3, 'Expected one prefix and two payload windows');
  await assert.rejects(c.scoreReadJson(file, {...entry, limit: file.size - 1}, read, timing), /scoreInvalidZip/);
  await assert.rejects(read(file.size - 1, 2), /scoreInvalidZip/, 'Reading past EOF must fail');
}
now += 20;
context.scheduler = {yield: async () => { context.downloadState.stop = true; }};
await assert.rejects(c.scoreCrc(stored), /stopped/, 'A stop received while yielded must interrupt CRC');
assert.throws(() => c.scoreCheck(), /stopped/);
console.log('PASS score core: ZIP windows, CRC32, time slicing, Python rounding, single/multi-chain stats, CSV escaping, best selection, manifest matching, collisions and stop');
