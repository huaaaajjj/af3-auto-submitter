// Fast, dependency-free checks for the actual userscript's local score functions.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('./af3-auto-submitter.user.js', import.meta.url), 'utf8');
const start = source.indexOf('    // --- Local score extraction:');
const end = source.indexOf('    // --- End local score extraction.', start);
assert(start > 0 && end > start, 'Score module boundaries changed');
let now = 0, timerYields = 0;
const cacheLogs = [];
const context = vm.createContext({
  Blob, TextDecoder, Uint8Array, Uint32Array, DataView, ArrayBuffer, ReadableStream,
  document: { hidden: false },
  performance: {now: () => now},
  downloadState: { stop: false },
  makeStoppedError: () => Object.assign(Error('stopped'), { isUserStop: true }),
  isUserStopError: error => !!error?.isUserStop,
  sleep: () => { timerYields++; return new Promise(setImmediate); },
  t: (key, vars = {}) => key + ': ' + JSON.stringify(vars),
  addLog: (message, level) => cacheLogs.push({message, level}),
});
vm.runInContext(source.slice(start, end) + `
globalThis.core = {scoreRound,scoreCsv,scoreStructure,scoreRequest,scoreSummary,scoreReadArchive,scoreFields,
  scoreOutputs,scoreBest,scoreCheck,scoreCrc,scoreZipReader,scoreReadJson,scoreReadCache,scoreCachedArchive,
  scoreCacheOutput,SCORE_READ_WINDOW,SCORE_CACHE_VERSION};`, context);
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
    long_peptide:'ACDE',short_peptide:'FGH',long_peptide_len:4,short_peptide_len:3,
    chain_sequence_A:'ACDE',chain_length_A:4,chain_sequence_B:'FGH',chain_length_B:3,
    _sequences:JSON.stringify([{id:'A',type:'proteinChain',sequence:'ACDE'},{id:'B',type:'proteinChain',sequence:'FGH'}]),...extra};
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
const single = row('solo', .9, {n_chains:1,chain_ids:'A',short_peptide:'',short_peptide_len:0,chain_iptm_A:null,
  chain_sequence_B:'',chain_length_B:'',_sequences:JSON.stringify([{id:'A',type:'proteinChain',sequence:'ACDE'}])});
const triple = row('tri', .8, {n_chains:3,chain_ids:'A;B;C',chain_iptm_C:.4,pair_iptm_A_C:.5,pair_iptm_C_A:.6,
  long_peptide:'',short_peptide:'',long_peptide_len:'',short_peptide_len:'',chain_sequence_C:'IK',chain_length_C:2,
  _sequences:JSON.stringify([{id:'A',type:'proteinChain',sequence:'ACDE'},{id:'B',type:'proteinChain',sequence:'FGH'},{id:'C',type:'proteinChain',sequence:'IK'}])});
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
// Expanded request chains, ID-based joins and all three summary CSV types.
const plain = value => JSON.parse(JSON.stringify(value));
const requestEntry = {name:'complex/fold_complex_job_request.json',job:'complex'};
const request = sequences => [{name:'complex',sequences}];
const protein = (sequence, count) => ({proteinChain:{sequence,...(count === undefined ? {} : {count})}});
const mixedEntities = [protein('ACDE',2),{ligand:{ligand:'CCD_ATP'}},{rnaSequence:{sequence:'AUU'}},
  {ion:{ion:'MG',count:2}},{dnaSequence:{sequence:'ACGT'}}];
const expanded = [
  {id:'A',type:'proteinChain',sequence:'ACDE'},{id:'B',type:'proteinChain',sequence:'ACDE'},
  {id:'C',type:'ligand',sequence:null},{id:'D',type:'rnaSequence',sequence:'AUU'},
  {id:'E',type:'ion',sequence:null},{id:'F',type:'ion',sequence:null},{id:'G',type:'dnaSequence',sequence:'ACGT'}];
assert.deepEqual(plain(c.scoreRequest(requestEntry,request(mixedEntities))),{name:'complex',chains:expanded});
assert.deepEqual(plain(c.scoreRequest(requestEntry,request([protein('ACDE',2)])).chains),
  plain(c.scoreRequest(requestEntry,request([protein('ACDE'),protein('ACDE')])).chains),'Identical copies were collapsed');
assert.equal(c.scoreRequest(requestEntry,[{sequences:[protein('ACDE')]}]).name,'complex','Missing name must fall back to job');
for (const entity of mixedEntities) for (const count of [null,0,-1,1.5,101,Number.MAX_SAFE_INTEGER,Number.MAX_SAFE_INTEGER+1,'2',true]) {
  const [type,body] = Object.entries(entity)[0];
  assert.throws(()=>c.scoreRequest(requestEntry,request([{[type]:{...body,count}}])),/scoreInvalidData/,`Invalid ${type} count ${count}`);
}
for (const data of [[],{},[null],[{sequences:null}],request([null]),request([{unknown:{sequence:'ACDE'}}]),
  request([{proteinChain:{sequence:'ACDE'},ion:{ion:'MG'}}]),[{name:42,sequences:[protein('ACDE')]}],
  [...request([protein('ACDE')]),...request([protein('ACDE')])]]) {
  assert.throws(()=>c.scoreRequest(requestEntry,data),/scoreInvalidData/,'Invalid request shape/type/name');
}
for (const type of ['proteinChain','rnaSequence','dnaSequence','ion','ligand']) {
  for (const body of [null,[],'invalid']) assert.throws(()=>c.scoreRequest(requestEntry,request([{[type]:body}])),/scoreInvalidData/);
}
for (const type of ['proteinChain','rnaSequence','dnaSequence']) {
  for (const sequence of [undefined,null,42,'A'.repeat(100001)]) {
    assert.throws(()=>c.scoreRequest(requestEntry,request([{[type]:{sequence}}])),/scoreInvalidData/,'Sequence must be a bounded string');
  }
  assert.equal(c.scoreRequest(requestEntry,request([{[type]:{sequence:'A'.repeat(100000)}}])).chains[0].sequence.length,100000);
}
const hundred = c.scoreRequest(requestEntry,request([protein('ACDE',100)])).chains;
assert.equal(hundred.length,100);
assert.deepEqual([0,25,26,27,99].map(i=>hundred[i].id),['A','Z','AA','BA','VC'],'mmCIF uses reverse, not Excel, spreadsheet IDs');
assert.throws(()=>c.scoreRequest(requestEntry,request([protein('ACDE',100),{ion:{ion:'MG'}}])),/scoreInvalidData/,'Total expanded count exceeded 100');
function summary(ids, ranking_score=.8) {
  return {chain_ids:ids,ranking_score,iptm:.63,ptm:.81,chain_iptm:ids.map((_,i)=>(70+i)/100),
    chain_ptm:ids.map((_,i)=>(80+i)/100),chain_pair_iptm:ids.map((_,i)=>ids.map((_,j)=>(10+i*ids.length+j)/100)),
    chain_pair_pae_min:ids.map((_,i)=>ids.map((_,j)=>i*ids.length+j+1.25))};
}
for (const n of [1,2,3]) {
  const ids = ['A','B','C'].slice(0,n), reduced = c.scoreSummary({...requestEntry,model:0},summary(ids));
  assert.deepEqual(plain(reduced.ids),ids,'Summary ID order must be retained');
  assert.equal(reduced.row.iptm,.63,'Global ipTM must not be replaced by interface ipTM');
  assert.equal(reduced.row.interface_iptm,n===2?.11:'','Only two chains have an interface scalar');
  assert.equal(reduced.pairs.length,n*(n-1));
  if(n>1) {assert.equal(reduced.row.pair_iptm_A_B,.11);assert.equal(reduced.row.pair_iptm_B_A,n===2?.12:.13);}
}
assert.equal(c.scoreSummary({...requestEntry,model:0},{...summary(['A','B']),chain_pair_iptm:[[null,null],[null,null]]}).row.interface_iptm,'','Missing interface is blank, not zero');
// ponytail: stub only decoded ZIP entries here; browser fixtures exercise real ZIP bytes.
async function parsedArchive(entities, ids) {
  context.scoreTestEntries = [0,1].map(model=>({name:`complex/fold_complex_summary_confidences_${model}.json`,
    job:'complex',kind:'summary_confidences',model,data:summary(ids,.8+model/10)}));
  if(entities!==undefined) context.scoreTestEntries.push({...requestEntry,kind:'job_request',data:request(entities)});
  vm.runInContext('globalThis.scoreTestSaved = {scoreZipEntries,scoreReadJson}; scoreZipEntries = async () => scoreTestEntries; scoreReadJson = async (_file,entry) => entry.data;',context);
  try {return await c.scoreReadArchive({name:'core.zip',size:0});}
  finally {vm.runInContext('scoreZipEntries = scoreTestSaved.scoreZipEntries; scoreReadJson = scoreTestSaved.scoreReadJson;',context);}
}
const dualArchive = await parsedArchive([protein('FG'),protein('ACDEF')],['B','A']);
const monoArchive = await parsedArchive([protein('ACDE')],['A']);
const triArchive = await parsedArchive([protein('ACDE'),protein('FG'),protein('HIK')],['C','A','B']);
const copyArchive = await parsedArchive([protein('ACDE',3)],['B','C','A']);
const mixedArchive = await parsedArchive(mixedEntities,['G','C','A','F','D','B','E']);
const absentArchive = await parsedArchive(undefined,['B','A']);
const emptyArchive = await parsedArchive([protein('')],['A']);
const glycanProtein = {proteinChain:{sequence:'PREACHINGS',count:2,glycans:[{residues:'NAG',position:8}]}};
const glycanArchive = await parsedArchive([glycanProtein],['D','B','C','A']);
for (const [archive,sequences] of [[dualArchive,{A:'FG',B:'ACDEF'}],[monoArchive,{A:'ACDE'}],
  [triArchive,{A:'ACDE',B:'FG',C:'HIK'}],[copyArchive,{A:'ACDE',B:'ACDE',C:'ACDE'}],
  [mixedArchive,{A:'ACDE',B:'ACDE',C:null,D:'AUU',E:null,F:null,G:'ACGT'}],[absentArchive,{A:null,B:null}],[emptyArchive,{A:''}],[glycanArchive,{A:'PREACHINGS',B:'PREACHINGS',C:null,D:null}]]) {
  for (const row of archive.rows) for (const id of row.chain_ids.split(';')) {
    assert.equal(row['chain_sequence_'+id],sequences[id]??'','Sequence must be joined by generated ID, not summary position');
    assert.equal(row['chain_length_'+id],sequences[id]==null?'':sequences[id].length,'Absent sequence length must stay blank');
  }
}
assert.equal(dualArchive.rows[0].long_peptide,'FG','Legacy receptor remains in request order, not length order');
assert.equal(dualArchive.rows[0].long_peptide_len,2);
assert.equal(dualArchive.rows[0].short_peptide,'ACDEF');
assert.equal(dualArchive.rows[0].short_peptide_len,5);
assert.equal(absentArchive.rows[0].iptm,.63,'Request-free archive still exports metrics');
assert.equal(absentArchive.rows[0].long_peptide,'');assert.equal(absentArchive.rows[0].short_peptide,'');
assert.deepEqual(JSON.parse(mixedArchive.rows[0]._sequences),expanded,'Internal signature must keep expanded types and ligand/ion gaps');
assert.equal(JSON.parse(copyArchive.rows[0]._sequences).length,3,'Internal signature lost repeated copies');
const wideIds = ['BA',...Array.from(hundred).slice(0,26).map(chain=>chain.id),'AA'];
const wideArchive = await parsedArchive([protein('FIRST',26),{rnaSequence:{sequence:'UU'}},{dnaSequence:{sequence:'TTT'}}],wideIds);
assert.equal(wideArchive.rows[0].chain_ids,wideIds.join(';'),'Non-sorted >26 summary IDs changed');
assert.equal(wideArchive.rows[0].chain_sequence_BA,'TTT');assert.equal(wideArchive.rows[0].chain_length_BA,3);
assert.equal(wideArchive.rows[0].chain_sequence_AA,'UU');assert.equal(wideArchive.rows[0].chain_length_AA,2);
assert(c.scoreFields(wideArchive.rows,[]).includes('chain_sequence_BA'));
for (const archive of [triArchive,copyArchive,mixedArchive,wideArchive,glycanArchive]) for (const row of archive.rows) {
  for (const key of ['long_peptide','long_peptide_len','short_peptide','short_peptide_len']) assert.equal(row[key],'','Multimers must not be mislabeled as receptor/peptide');
  assert.equal(row.interface_iptm,'');
}
await assert.rejects(parsedArchive([protein('ACDE',3)],['A','B']),/scoreInvalidData/,'Request/summary count mismatch');
await assert.rejects(parsedArchive([protein('ACDE',3)],['A','B','D']),/scoreInvalidData/,'Request/summary ID-set mismatch');
const rnaArchive = await parsedArchive([{rnaSequence:{sequence:'ACDE'}}],['A']);
assert.throws(()=>c.scoreOutputs([{name:'protein.zip',...monoArchive},{name:'rna.zip',...rnaArchive}]),/scoreAmbiguous/,'Same sequence with a different entity type is a different job signature');
const copies21 = await parsedArchive([protein('ACDE',2),protein('FG')],['A','B','C']);
const copies12 = await parsedArchive([protein('ACDE'),protein('FG',2)],['A','B','C']);
assert.throws(()=>c.scoreOutputs([{name:'copies21.zip',...copies21},{name:'copies12.zip',...copies12}]),/scoreAmbiguous/,'Same total count with different copy allocation is ambiguous');
function simpleCsv(text) {
  const [fields,...lines] = text.replace(/^\uFEFF/,'').trimEnd().split('\r\n').map(line=>line.split(','));
  return {fields,rows:lines.map(values=>Object.fromEntries(fields.map((key,i)=>[key,values[i]])))};
}
for (const archive of [dualArchive,monoArchive,triArchive,copyArchive,mixedArchive,absentArchive]) {
  const outputs = c.scoreOutputs([{name:'core.zip',...archive}]).outputs;
  for (const name of ['core_scores_best.csv','all_scores.csv','all_scores_all_models.csv']) {
    const table = simpleCsv(outputs.find(output=>output.name===name).text);
    assert.equal(table.rows.length,name==='all_scores_all_models.csv'?2:1);
    assert(!table.fields.some(key=>/^_|^(sequences|chain_sequences|chain_lengths)$/.test(key)),'Internal/aggregate sequence arrays leaked into CSV');
    for (const row of table.rows) {
      const original = archive.rows.find(item=>item.model===Number(row.model));
      assert.equal(row.chain_ids,original.chain_ids);
      assert.equal(row.iptm,'0.63');assert.equal(row.interface_iptm,original.n_chains===2?'0.11':'');
      for (const id of original.chain_ids.split(';')) for (const prefix of ['chain_sequence_','chain_length_','chain_iptm_','chain_ptm_']) {
        const key = prefix+id;assert(table.fields.includes(key),'Missing '+key+' in '+name);
        assert.equal(row[key],String(original[key]),'Wrong '+key+' in '+name);
      }
      for (const i of original.chain_ids.split(';')) for (const j of original.chain_ids.split(';')) if(i!==j) {
        for (const prefix of ['pair_iptm_','pair_pae_min_']) {
          const key = prefix+i+'_'+j;assert(table.fields.includes(key),'Missing directional '+key+' in '+name);
          assert.equal(row[key],String(original[key]),'Wrong directional '+key+' in '+name);
        }
      }
      if(original.n_chains>=3) for (const key of name==='core_scores_best.csv'?['long_peptide','long_peptide_len','short_peptide','short_peptide_len']:['receptor_len','peptide','peptide_len']) assert.equal(row[key],'');
      if(archive===dualArchive&&name!=='core_scores_best.csv') {
        assert.equal(row.receptor_len,'2');assert.equal(row.peptide,'ACDEF');assert.equal(row.peptide_len,'5');
      }
    }
    if(name!=='all_scores_all_models.csv') assert.equal(table.rows[0].model,'1','Best report did not select the higher ranking model');
  }
}
// Cache migration and required per-ID fields, without touching the filesystem.
assert.equal(c.SCORE_CACHE_VERSION,2,'New row schema must reject v1 caches');
async function readCache(data) {
  const file = new Blob([JSON.stringify(data)]);
  return c.scoreReadCache({getFileHandle:async name=>{assert.equal(name,'.af3-zip-parse-cache.json');return {getFile:async()=>file};}});
}
const cacheEntry = {name:'core.zip',size:42,lastModified:100,rows:plain(mixedArchive.rows),pairs:plain(mixedArchive.pairs)};
const cacheItem = {name:cacheEntry.name,file:{size:42,lastModified:100}};
const stale = await readCache({version:1,archives:[cacheEntry]});
assert.equal(stale.entries.size,0,'A well-formed v1 cache was reused');assert(stale.before,'Rejected cache must preserve its write snapshot');
assert(cacheLogs.some(log=>log.level==='warn'&&log.message.includes('scoreCacheReadFailed')));
const cache = await readCache({version:2,archives:[cacheEntry]});
assert(c.scoreCachedArchive(cache,cacheItem),'Complete v2 multi-chain row was rejected');
const serialized = c.scoreCacheOutput(cache,[cacheEntry]);
const roundtripData = JSON.parse(await serialized.text.text());
assert.equal(roundtripData.version,2);assert.deepEqual(roundtripData.archives,[cacheEntry]);
const roundtrip = await readCache(roundtripData), cached = c.scoreCachedArchive(roundtrip,cacheItem);
assert(cached,'Serialized v2 cache cannot be read back');
assert.deepEqual(plain(c.scoreOutputs([{name:'core.zip',...cached}]).outputs),plain(c.scoreOutputs([{name:'core.zip',...mixedArchive}]).outputs),'Cache roundtrip changed CSV headers or values');
for (const [label,change] of [
  ['missing IDs',row=>{delete row.chain_ids;}],['count/ID mismatch',row=>{row.n_chains--;}],
  ['duplicate IDs',row=>{row.chain_ids=row.chain_ids.replace('G','C');}],['empty ID',row=>{row.chain_ids=row.chain_ids.replace('G','');}],
  ['missing sequence',row=>{delete row.chain_sequence_A;}],['missing length',row=>{delete row.chain_length_D;}],
  ['non-string sequence',row=>{row.chain_sequence_A=null;}],['array sequence',row=>{row.chain_sequence_A=['ACDE'];}],
  ['string length',row=>{row.chain_length_A='4';}],['wrong length',row=>{row.chain_length_A=99;}],
  ['negative length',row=>{row.chain_length_A=-1;}],['fractional length',row=>{row.chain_length_A=1.5;}],
  ['absent nonempty length',row=>{row.chain_length_A='';}],['length without sequence',row=>{row.chain_sequence_A='';row.chain_length_A=4;}],
  ['v2-tagged legacy row',row=>{for(const key of Object.keys(row))if(/^chain_(sequence|length)_/.test(key))delete row[key];}],
]) {
  const bad = plain(cacheEntry);change(bad.rows[0]);
  assert.equal(c.scoreCachedArchive({entries:new Map([[bad.name,bad]])},cacheItem),null,'Invalid cached '+label+' must reparse');
}
assert.equal(c.scoreCachedArchive(cache,{...cacheItem,file:{size:43,lastModified:100}}),null,'Changed ZIP size was reused');
assert.equal(c.scoreCachedArchive(cache,{...cacheItem,file:{size:42,lastModified:101}}),null,'Changed ZIP timestamp was reused');
const glycanEntry = {...cacheEntry,rows:plain(glycanArchive.rows),pairs:plain(glycanArchive.pairs)};
const glycanCache = await readCache({version:2,archives:[glycanEntry]});
const glycanCached = c.scoreCachedArchive(glycanCache,cacheItem);
assert(glycanCached,'Output glycan chains must remain reusable with blank sequence lengths');
assert.equal(JSON.parse(glycanCached.rows[0]._sequences).length,2);
assert.equal(glycanCached.rows[0].n_chains,4);
assert.deepEqual(plain(c.scoreOutputs([{name:'core.zip',...glycanCached}]).outputs),plain(c.scoreOutputs([{name:'core.zip',...glycanArchive}]).outputs),'Glycan cache changed CSV values');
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
console.log('PASS score core: request expansion/types/reverse mmCIF IDs, ID joins and additional output glycan chains, single/dual/multi-chain CSVs, typed signatures, v1/v2 cache validation/roundtrip, ZIP windows, CRC32, time slicing, rounding, manifest matching, collisions and stop');
