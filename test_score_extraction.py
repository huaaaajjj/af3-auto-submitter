"""Offline userscript extraction regressions; synthetic ZIPs, isolated headless browser.

AF_SCORE_TEST_CASES selects cases; AF_TEST_SERVER_ONLY=1 serves them for ego-lite.
No AlphaFold, login profiles or user data.
"""
import base64
import io
import json
import os
from pathlib import Path
import runpy
import struct
import warnings
import zipfile


def make_zip(variant=1, compression=zipfile.ZIP_DEFLATED, change=None):
    entries = {}
    scores = {'protein_A': [.70, .80], 'protein_B': [.90, .85]} if variant == 1 else {'protein_A': [.95, .40], 'protein_B': [.75, .88]}
    for job, ranks in scores.items():
        slug = job.lower()
        entries[f'{slug}/fold_{slug}_job_request.json'] = [{'name': job, 'modelSeeds': [], 'sequences': [
            {'proteinChain': {'sequence': 'ACDEFGHIKLMNPQRSTVWY', 'count': 1}},
            {'proteinChain': {'sequence': 'GAVLIPFYW', 'count': 1}}], 'dialect': 'alphafoldserver', 'version': 1}]
        for model, rank in enumerate(ranks):
            entries[f'{slug}/fold_{slug}_summary_confidences_{model}.json'] = {
                'iptm': rank - .2, 'ptm': .81, 'ranking_score': rank, 'fraction_disordered': .05, 'has_clash': 0,
                'chain_ids': ['A', 'B'], 'chain_iptm': [.72, rank - .2], 'chain_ptm': [.81, .02],
                'chain_pair_iptm': [[.72, rank - .2], [rank - .2, .02]], 'chain_pair_pae_min': [[.75, 2.5 + model], [3 + model, .76]]}
            entries[f'{slug}/fold_{slug}_full_data_{model}.json'] = {
                'pae': [[1, 2, 3, 4], [2, 1, 5, 6], [3, 5, 1, 2], [4, 6, 2, 1]],
                'atom_plddts': [90, 80, 70, 60], 'token_chain_ids': ['A', 'A', 'B', 'B']}
    if change:
        change(entries)
    output = io.BytesIO()
    with warnings.catch_warnings(), zipfile.ZipFile(output, 'w', compression=compression) as archive:
        warnings.simplefilter('ignore', UserWarning)
        for name, value in entries.items():
            archive.writestr(name, json.dumps(value) if not isinstance(value, str) else value)
            if variant == 3:
                archive.writestr(name, json.dumps(value))
    return output.getvalue()


def mutate(data, kind):
    data = bytearray(data)
    central = data.index(b'PK\x01\x02')
    if kind == 'crc':
        payload = 30 + struct.unpack_from('<H', data, 26)[0] + struct.unpack_from('<H', data, 28)[0]
        data[payload + 5] ^= 1
    elif kind in ('deflate-crc', 'deflate-short', 'deflate-long', 'deflate-truncated', 'deflate-extra'):
        # Keep both headers consistent so the stream itself must detect the error.
        last = data.rindex(b'PK\x01\x02')
        local = struct.unpack_from('<I', data, last + 42)[0]
        crc, compressed, length = struct.unpack_from('<III', data, last + 16)
        if kind == 'deflate-crc':
            crc ^= 1
        elif kind == 'deflate-short':
            length -= 1
        elif kind == 'deflate-long':
            length += 1
        elif kind == 'deflate-truncated':
            compressed -= 1
        else:
            # Include a matching gzip footer inside the ZIP payload. Extra bytes must fail.
            data[central:central] = struct.pack('<II', crc, length)
            last += 8
            compressed += 8
            struct.pack_into('<I', data, len(data) - 6, central + 8)
        for offset in (local + 14, last + 16):
            struct.pack_into('<III', data, offset, crc, compressed, length)
    elif kind == 'encrypted':
        struct.pack_into('<H', data, central + 8, struct.unpack_from('<H', data, central + 8)[0] | 1)
    elif kind == 'zip64':
        struct.pack_into('<H', data, len(data) - 22 + 10, 0xffff)
    elif kind == 'local-name':
        data[30] ^= 1
    return bytes(data)


def broken_summary(entries):
    next(value for key, value in entries.items() if 'summary_confidences' in key)['ranking_score'] = None


def broken_full(entries):
    next(value for key, value in entries.items() if '_full_data_' in key)['pae'][0].pop()


def missing_full(entries):
    for key in list(entries):
        if '_full_data_' in key:
            del entries[key]


def flat_entries(entries):
    flattened = {key.rsplit('/', 1)[-1]: value for key, value in entries.items()}
    entries.clear()
    entries.update(flattened)


def reordered(entries):
    # Summaries precede their requests and details, and the higher-numbered tied model comes first.
    entries['protein_b/fold_protein_b_summary_confidences_1.json']['ranking_score'] = .9
    descending = sorted(entries.items(), reverse=True)
    entries.clear()
    entries.update(descending)


def null_iptm(entries):
    for key, value in entries.items():
        if 'summary_confidences' in key:
            value['iptm'] = None


def chain_entries(entries, sequences, ids):
    """Keep both ZIP variants' job signatures identical while varying model ranks."""
    n = len(ids)
    for name, value in list(entries.items()):
        if '_job_request' in name:
            if sequences is None:
                del entries[name]
            else:
                value[0]['sequences'] = sequences
        elif 'summary_confidences' in name:
            value.update(chain_ids=ids, chain_iptm=[(70 + i) / 100 for i in range(n)],
                         chain_ptm=[(80 + i) / 100 for i in range(n)],
                         chain_pair_iptm=[[(10 + i * n + j) / 100 for j in range(n)] for i in range(n)],
                         chain_pair_pae_min=[[i * n + j + 1.25 for j in range(n)] for i in range(n)])
        elif '_full_data_' in name:
            value.update(pae=[[0 if i == j else i + j + 1 for j in range(n)] for i in range(n)],
                         atom_plddts=[90] * n, token_chain_ids=ids)


CHAIN_FIXTURES = {
    'single-chain': ([{'proteinChain': {'sequence': 'ACDE'}}], ['A']),
    'three-chain': ([{'proteinChain': {'sequence': sequence}} for sequence in ('ACDE', 'FG', 'HIK')], ['C', 'A', 'B']),
    'repeated-copy': ([{'proteinChain': {'sequence': 'ACDE', 'count': 3}}], ['B', 'C', 'A']),
    'mixed-entity': ([{'proteinChain': {'sequence': 'ACDE', 'count': 2}}, {'ligand': {'ligand': 'CCD_ATP'}},
                      {'rnaSequence': {'sequence': 'AUU'}}, {'ion': {'ion': 'MG', 'count': 2}},
                      {'dnaSequence': {'sequence': 'ACGT'}}], ['G', 'C', 'A', 'F', 'D', 'B', 'E']),
    'glycosylated': ([{'proteinChain': {'sequence': 'PREACHINGS', 'glycans': [{'residues': 'NAG', 'position': 8}]}}], ['B', 'A']),
    'glycan-multi': ([{'proteinChain': {'sequence': 'NVTNAT', 'glycans': [{'residues': 'NAG', 'position': 1}, {'residues': 'BMA', 'position': 4}]}},
                      {'proteinChain': {'sequence': 'ACDE'}}, {'ligand': {'ligand': 'CCD_ATP'}},
                      {'rnaSequence': {'sequence': 'AUU'}}], ['F', 'C', 'A', 'E', 'D', 'B']),
    'glycan-copy': ([{'proteinChain': {'sequence': 'PREACHINGS', 'count': 2, 'glycans': [{'residues': 'NAG', 'position': 8}]}}], ['D', 'B', 'C', 'A']),
    'missing-request': (None, ['B', 'A']),
    'mismatched-ids': ([{'proteinChain': {'sequence': 'ACDE', 'count': 3}}], ['A', 'B', 'D']),
    'mismatched-count': ([{'proteinChain': {'sequence': 'ACDE', 'count': 3}}], ['A', 'B']),
}


FIXTURES = {name: base64.b64encode(data).decode('ascii') for name, data in {
    'one': make_zip(), 'two': make_zip(2), 'stored': make_zip(compression=zipfile.ZIP_STORED),
    'flat': make_zip(change=flat_entries), 'reordered': make_zip(change=reordered),
    'bzip': make_zip(compression=zipfile.ZIP_BZIP2), 'duplicate': make_zip(3),
    'crc': mutate(make_zip(compression=zipfile.ZIP_STORED), 'crc'),
    **{kind: mutate(make_zip(), kind) for kind in ('deflate-crc', 'deflate-short', 'deflate-long', 'deflate-truncated', 'deflate-extra')},
    'encrypted': mutate(make_zip(), 'encrypted'), 'zip64': mutate(make_zip(), 'zip64'),
    'local-name': mutate(make_zip(), 'local-name'),
    'traversal': make_zip(change=lambda entries: entries.update({'../escape.json': {}})),
    'bad-json': make_zip(change=lambda entries: entries.update({next(key for key in entries if 'summary_confidences' in key): '{broken'})),
    'bad-summary': make_zip(change=broken_summary), 'bad-full': make_zip(change=broken_full),
    'missing-full': make_zip(change=missing_full), 'null-iptm': make_zip(change=null_iptm),
}.items()}
for name, (sequences, ids) in CHAIN_FIXTURES.items():
    for suffix, variant in (('', 1), ('-two', 2)):
        data = make_zip(variant, change=lambda entries, sequences=sequences, ids=ids: chain_entries(entries, sequences, ids))
        FIXTURES[name + suffix] = base64.b64encode(data).decode('ascii')

history = runpy.run_path(str(Path(__file__).with_name('test_download.py')))['CASE']
CASE = history.split('const reviewChecks=', 1)[0] + r'''
window.WIZ_global_data={oPEP7c:'fixture@example.com'};
localStorage.setItem('af3-dev-panel-language','en');
const zipFixtures=__FIXTURES__;
const fs={pickers:0,options:[],confirms:[],commits:[],aborts:0,removed:[],writers:[],mtime:100,contentReads:0,scanApproved:false,progress:{scan:0,reads:[],writes:[]}};
const absent=()=>new DOMException('Missing','NotFoundError');
class Directory {
 constructor(name){this.kind='directory';this.name=name;this.files=new Map();this.dirs=new Map()}
 put(name,data){
  const file=new File([data],name,{lastModified:++fs.mtime});
  if(name.endsWith('.zip')){const slice=file.slice.bind(file);file.slice=(...args)=>{assert(fs.scanApproved,'Read archive content before scan confirmation');
   if(id==='score-progress'){
    const progress=ui('score-progress'),label=ui('score-progress-text');
    assert(progress&&!progress.hidden&&label&&!label.hidden,'ZIP extraction progress is not visible');
    assert(progress.tagName==='PROGRESS'&&progress.max===2&&progress.value===(name==='folds_one.zip'?0:1),'ZIP progress counted the current unfinished archive');
    assert(progress.getAttribute('aria-labelledby')===label.id,'Progress bar has no accessible label');
    assert(label.textContent.includes(name==='folds_one.zip'?'0/2 (0%)':'1/2 (50%)'),'ZIP progress text/count is wrong: '+label.textContent);
    fs.progress.reads.push(progress.value);
   }
   fs.contentReads++;return slice(...args)}}
  this.files.set(name,file);
 }
 async *entries(){
  if(id==='score-progress'){
   const progress=ui('score-progress');
   assert(progress&&!progress.hidden&&!progress.hasAttribute('value'),'Unknown directory scan showed missing or fabricated determinate progress');
   fs.progress.scan++;
  }
  for(const name of this.files.keys())yield [name,await this.getFileHandle(name)];for(const entry of this.dirs)yield entry}
 async isSameEntry(other){return other===this}
 async resolve(other){if(other===this)return [];for(const [name,dir] of this.dirs){const path=await dir.resolve(other);if(path)return [name,...path]}return null}
 async getDirectoryHandle(name,options={}){if(!this.dirs.has(name)){if(!options.create)throw absent();this.dirs.set(name,new Directory(name))}return this.dirs.get(name)}
 async getFileHandle(name,options={}){
  if(!this.files.has(name)){if(!options.create)throw absent();this.put(name,'')}
  const dir=this;
  return {name,kind:'file',async isSameEntry(other){return other.name===name},async getFile(){
   if(id==='score-stop-read'&&name.endsWith('.zip'))ui('download-stop').click();
   if(!dir.files.has(name))throw absent();return dir.files.get(name);
  },async createWritable(options={}){
   fs.writers.push(options.mode);const csv=name.endsWith('.csv');let staged='';
   if(name==='.af3-zip-parse-cache.json'&&fs.denyCache)throw new DOMException('Locked','NoModificationAllowedError');
   if(csv&&id==='score-write-denied')throw new DOMException('Disk full','QuotaExceededError');
   return {async write(data){
    if(csv&&id==='score-progress'){
     const progress=ui('score-progress'),label=ui('score-progress-text');
     assert(progress&&!progress.hidden&&progress.max===7&&progress.value===fs.commits.length,'CSV progress advanced before successful file close');
     assert(label.textContent.includes(fs.commits.length+'/7'),'CSV progress text is wrong: '+label.textContent);
     fs.progress.writes.push(progress.value);
    }
    if(csv&&id==='score-partial'&&fs.commits.length===1)throw new DOMException('Disk full','QuotaExceededError');
    staged=data;
    if(csv&&id==='score-cleanup-failure')throw Error('Synthetic write failure');
    if(csv&&id==='score-stop-cleanup-failure')ui('download-stop').click();
    if(csv&&id==='score-stop-write')ui('download-stop').click();
    if(csv&&id==='score-manifest-change')batch.put('manifest.json',manifestText+' ');
   },async close(){
    if(csv&&id==='score-close-denied')throw new DOMException('Locked','NoModificationAllowedError');
    dir.put(name,staged);if(csv){fs.commits.push(name);if(id==='score-stop-close')ui('download-stop').click()}
   },async abort(){fs.aborts++}};
  }};
 }
 async removeEntry(name){if(id.includes('cleanup-failure'))throw new DOMException('Denied','NotAllowedError');if(!this.files.has(name))throw absent();this.files.delete(name);fs.removed.push(name)}
}
const batch=new Directory('af3_20261120000000_0123abcd'),results=new Directory('results');
batch.dirs.set('results',results);
const records=['protein_A','protein_B','missing_job'];
const manifest={format:'af3-fasta-batches',version:1,revision:3,runId:'20261120000000_0123abcd',generationComplete:true,
 source:{name:'synthetic.fasta',records:records.length},settings:{batchSize:30,sequenceFormat:'protein-lines'},
 batches:[{index:1,status:'imported',jsonFile:'synthetic_part001.json',fastaFile:'synthetic_part001.fasta',account:'fixture@example.com',attempts:[],
 jobs:records.map((name,i)=>({record:i+1,header:name,name,chainLengths:[20,9],importStatus:'confirmed',predictionStatus:'completed',jobId:'job-'+i}))}]};
let manifestText=JSON.stringify(manifest);
batch.put('manifest.json',manifestText);
const sequences=['ACDEFGHIKLMNPQRSTVWY','GAVLIPFYW'];
const inputJson=JSON.stringify(records.map(name=>({name,sequences:sequences.map(sequence=>({proteinChain:{sequence,count:1}})),modelSeeds:[],dialect:'alphafoldserver',version:1})));
const inputFasta=records.map(name=>'>'+name+'\n'+sequences.join('\n')).join('\n')+'\n';
batch.put('synthetic_part001.json',inputJson);batch.put('synthetic_part001.fasta',inputFasta);
const bytes=key=>Uint8Array.from(atob(zipFixtures[key]),char=>char.charCodeAt(0));
const fixture=id.slice('score-'.length);
const chainFixture=__CHAIN_FIXTURES__.includes(fixture)||['multi-cache','glycan-cache'].includes(fixture);
const primary=fixture==='glycan-cache'?'glycan-multi':fixture==='multi-cache'?'mixed-entity':Object.hasOwn(zipFixtures,fixture)?fixture:'one';
const secondary=chainFixture?primary+'-two':'two';
results.put('folds_one.zip',bytes(primary));results.put('protein_B__1234.zip',bytes(secondary));
if(id==='score-empty')results.files.clear();
if(id==='score-corrupt')results.put('folds_one.zip',new Uint8Array([80,75,3,4,0]));
if(id==='score-missing-results')batch.dirs.delete('results');
if(id==='score-bad-manifest')batch.put('manifest.json','{broken');
const reused=['score-reuse','score-reuse-no-picker','score-unrelated-open','score-local-manifest','score-local-manifest-invalid'].includes(id);
const standalone=['score-standalone','score-nested','score-unrelated-open','score-scan-cancel','score-picker-default','score-duplicate-basenames','score-reentry','score-progress'].includes(id);
const output=reused||standalone?results:batch;
if(id==='score-nested'||id==='score-duplicate-basenames'){
 const nested=new Directory('nested');nested.put(id==='score-nested'?'extra.zip':'folds_one.zip',bytes('two'));results.dirs.set('nested',nested);
}
if(['score-existing','score-cancel','score-write-denied','score-close-denied','score-stop-write','score-output-change'].includes(id))output.put('all_scores.csv','old CSV sentinel');
window.showDirectoryPicker=async options=>{
 fs.pickers++;fs.options.push(options);assert(options.mode==='readwrite','Wrong folder permission request');
 if(!fs.restoring&&id==='score-picker-stop')ui('download-stop').click();
 if(!fs.restoring&&id==='score-reentry')ui('download-extract').dispatchEvent(new MouseEvent('click',{bubbles:true}));
 if(id==='score-picker-cancel')throw new DOMException('Cancelled','AbortError');
 if(id==='score-picker-denied')throw new DOMException('Denied','NotAllowedError');
 return fs.restoring?batch:reused||standalone?results:batch;
};
window.confirm=message=>{
 fs.confirms.push(message);
 const scan=message.startsWith('Chosen folder:');
 if(scan){assert(fs.contentReads===0,'Preview ran after archive parsing');if(id==='score-preview-change')results.put('folds_one.zip',bytes('two'));fs.scanApproved=id!=='score-scan-cancel';return fs.scanApproved}
 if(id==='score-progress'){
  const progress=ui('score-progress'),label=ui('score-progress-text');
  assert(progress&&!progress.hidden&&progress.max===2&&progress.value===2,'Finished parsing progress was not reported before write confirmation');
  assert(label.textContent.includes('2/2 (100%)'),'Final ZIP parsing percentage is wrong');
  assert(uiStatus().includes('preparing CSV'),'Missing report-preparation phase');
  ui('language-select').value='zh';ui('language-select').dispatchEvent(new Event('change'));
  assert(label.textContent.includes('ZIP 已处理')&&progress.value===2,'Progress translation reset its value');
  ui('language-select').value='en';ui('language-select').dispatchEvent(new Event('change'));
 }
 if(id==='score-output-change')output.put('all_scores.csv','new external CSV');
 return id!=='score-cancel'&&!fs.rejectWrite;
};
const uiStatus=()=>ui('download-status')?.textContent||'';
async function waitFor(read,label,timeout=15000){const end=Date.now()+timeout;while(Date.now()<end){if(read())return;await pause(20)}throw Error(label+': '+uiStatus()+'; '+state.errors.join('; '))}
function csv(text){
 text=text.replace(/^﻿/,'');const rows=[],row=[];let field='',quote=false;
 for(let i=0;i<text.length;i++){const c=text[i];
  if(c==='"'){if(quote&&text[i+1]==='"'){field+='"';i++}else quote=!quote}
  else if(c===','&&!quote){row.push(field);field=''}
  else if((c==='\r'||c==='\n')&&!quote){if(c==='\r'&&text[i+1]==='\n')i++;row.push(field);rows.push(row.splice(0));field=''}
  else field+=c;
 }
 if(field||row.length){row.push(field);rows.push(row)}return rows;
}
async function table(name){
 const file=(name.startsWith('all_scores')?output:results).files.get(name);assert(file,'Missing '+name+'; '+uiStatus());
 const bom=new Uint8Array(await file.slice(0,3).arrayBuffer());
 assert(bom.join(',')==='239,187,191','Missing CSV BOM: '+name);
 return csv(await file.text());
}
const chainCases={
 'single-chain':{ids:['A'],sequences:{A:'ACDE'}},
 'three-chain':{ids:['C','A','B'],sequences:{A:'ACDE',B:'FG',C:'HIK'}},
 'repeated-copy':{ids:['B','C','A'],sequences:{A:'ACDE',B:'ACDE',C:'ACDE'}},
 'mixed-entity':{ids:['G','C','A','F','D','B','E'],sequences:{A:'ACDE',B:'ACDE',C:null,D:'AUU',E:null,F:null,G:'ACGT'}},
 'glycosylated':{ids:['B','A'],sequences:{A:'PREACHINGS',B:null}},
 'glycan-multi':{ids:['F','C','A','E','D','B'],sequences:{A:'NVTNAT',B:'ACDE',C:null,D:'AUU',E:null,F:null}},
 'glycan-copy':{ids:['D','B','C','A'],sequences:{A:'PREACHINGS',B:'PREACHINGS',C:null,D:null}},
 'missing-request':{ids:['B','A'],sequences:{A:null,B:null}}
};
async function checkChainReports(key){
 const expected=chainCases[key],ids=expected.ids,n=ids.length;
 for(const name of ['folds_one_scores_best.csv','protein_B__1234_scores_best.csv','all_scores.csv','all_scores_all_models.csv']){
  const report=await table(name),fields=report[0],ix=key=>{const i=fields.indexOf(key);assert(i>=0,'Missing '+key+' in '+name);return i};
  assert(report.length===(name==='all_scores_all_models.csv'?9:3),'Wrong model count in '+name);
  assert(new Set(fields).size===fields.length&&!fields.some(key=>/^_|^(sequences|chain_sequences|chain_lengths)$/.test(key)),'Duplicate or aggregate/internal sequence headers in '+name);
  for(const row of report.slice(1)){
   assert(row[ix('chain_ids')]===ids.join(';')&&row[ix('n_chains')]===String(n),'Summary IDs were reordered in '+name);
   assert(row[ix('iptm')]===String(Math.round((Number(row[ix('ranking_score')])-.2)*100)/100),'Global ipTM changed in '+name);
   assert(row[ix('interface_iptm')]===(n===2?'0.11':''),'Interface scalar was fabricated for '+n+' chains');
   assert(row[ix('n_tokens')]===String(n)&&row[ix('plddt_mean')]==='90','Full-data metrics were lost');
   assert(row[ix('pae_inter_min')]===(n===1?'':'2'),'Single/multi-chain PAE statistics changed');
   for(const [i,id] of ids.entries()){
    const sequence=expected.sequences[id];
    assert(row[ix('chain_sequence_'+id)]===(sequence??''),'Wrong sequence for '+id+' in '+name);
    assert(row[ix('chain_length_'+id)]===(sequence==null?'':String(sequence.length)),'Missing length became zero or wrong length for '+id);
    assert(row[ix('chain_iptm_'+id)]===String((70+i)/100)&&row[ix('chain_ptm_'+id)]===String((80+i)/100),'Chain metrics lost original summary order');
    for(const [j,other] of ids.entries())if(i!==j){
     assert(row[ix('pair_iptm_'+id+'_'+other)]===String((10+i*n+j)/100),'Directional pair ipTM changed');
     assert(row[ix('pair_pae_min_'+id+'_'+other)]===String(i*n+j+1.25),'Directional pair PAE changed');
    }
   }
   const merged=name.startsWith('all_scores');
   if(n>=3)for(const field of merged?['receptor_len','peptide','peptide_len']:['long_peptide','long_peptide_len','short_peptide','short_peptide_len'])assert(row[ix(field)]==='','Multimer populated legacy '+field);
   else if(key==='single-chain'||key==='glycosylated'){
    const sequence=expected.sequences.A;
    assert(row[ix(merged?'receptor_len':'long_peptide_len')]===String(sequence.length)&&row[ix(merged?'peptide':'short_peptide')]==='','Single-protein legacy fields changed');
    if(!merged)assert(row[ix('long_peptide')]===sequence,'Protein sequence was lost');
    assert(['','0'].includes(row[ix(merged?'peptide_len':'short_peptide_len')]),'Missing partner length was fabricated');
   }else{
    for(const field of merged?['peptide']:['long_peptide','short_peptide'])assert(row[ix(field)]==='','Request-free archive invented a sequence');
    for(const field of merged?['receptor_len','peptide_len']:['long_peptide_len','short_peptide_len'])assert(['','0'].includes(row[ix(field)]),'Invalid legacy absent-sequence compatibility length');
   }
  }
  if(name==='all_scores.csv'){
   assert(report[1][ix('job')]==='protein_a'&&report[1][ix('ranking_score')]==='0.95'&&report[1][ix('model')]==='0','Multi-chain global best/manifest order changed');
   assert(report[2][ix('job')]==='protein_b'&&report[2][ix('ranking_score')]==='0.9'&&report[2][ix('model')]==='0','Second global best changed');
  }
  if(name==='folds_one_scores_best.csv')assert(report[1][ix('job')]==='protein_b'&&report[2][ix('model')]==='1','Per-ZIP best model selection changed');
 }
 for(const name of ['folds_one_scores_pairs.csv','protein_B__1234_scores_pairs.csv']){
  const pairs=await table(name),ix=key=>pairs[0].indexOf(key);
  assert(pairs.length===1+4*n*(n-1),'Wrong directed pair count in '+name);
  for(const row of pairs.slice(1)){
   const i=ids.indexOf(row[ix('chain_i')]),j=ids.indexOf(row[ix('chain_j')]);
   assert(i>=0&&j>=0&&i!==j&&row[ix('pair_iptm')]===String((10+i*n+j)/100)&&row[ix('pair_pae_min')]===String(i*n+j+1.25),'Wrong directed pair values in '+name);
  }
 }
}
(async()=>{
 const script=document.createElement('script');script.src='/script.js';document.head.append(script);
 await waitFor(()=>ui('download-extract'),'Missing extraction button');
 assert(!ui('download-extract').disabled,'Local extraction must work without a website scan');
 if(id==='score-progress')assert(ui('score-progress')?.hidden&&ui('score-progress-text')?.hidden,'Extraction progress was visible before starting');
 assert(!ui('download-save')&&!document.getElementById('af3-dev-panel').shadowRoot.textContent.includes('Saves separate ZIPs'),'Removed ZIP-save button/help is still present');

 if(reused){
  const hash=async text=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text))),v=>v.toString(16).padStart(2,'0')).join('');
  manifest.batches[0].jsonSha256=await hash(inputJson);manifest.batches[0].fastaSha256=await hash(inputFasta);
  batch.put('manifest.json',JSON.stringify(manifest));fs.restoring=true;ui('fasta-restore').click();
  await waitFor(()=>ui('fasta-stop').hidden,'Restore did not finish');
  assert(ui('fasta-status').textContent.includes('Choose the batch folder'),'Restore failed: '+ui('fasta-status').textContent);
  fs.restoring=false;
  if(id==='score-reuse-no-picker')window.showDirectoryPicker=undefined;
  if(id==='score-unrelated-open')batch.dirs.delete('results');
  if(id==='score-local-manifest'||id==='score-local-manifest-invalid'){
   const local=structuredClone(manifest);local.source.records=2;
   local.batches[0].jobs=[local.batches[0].jobs[1],local.batches[0].jobs[0]].map((job,index)=>({...job,record:index+1}));
   results.put('manifest.json',id==='score-local-manifest-invalid'?'{broken':JSON.stringify(local));
  }

 }
 if(id==='score-no-picker')window.showDirectoryPicker=undefined;
 if(id==='score-no-decompressor')window.DecompressionStream=undefined;
 if(id==='score-buffered'){
  const stream=Blob.prototype.stream;
  fs.streams=0;
  Blob.prototype.stream=function(){fs.streams++;return stream.call(this)};
 }
 if(id==='score-stop-inflate'){
  const read=ReadableStreamDefaultReader.prototype.read;
  ReadableStreamDefaultReader.prototype.read=async function(){
   const chunk=await read.call(this);
   if(!chunk.done){ReadableStreamDefaultReader.prototype.read=read;fs.stoppedInStream=true;ui('download-stop').click()}
   return chunk;
  };
 }
 if(['score-cache','score-multi-cache','score-glycan-cache'].includes(id)){
  const name='.af3-zip-parse-cache.json',skip=ui('score-skip-parsed');
  assert(!skip.checked&&skip.closest('label').textContent.includes('Skip already parsed ZIPs'),'Skip should be opt-in with a visible label');
  const run=async(reads,csvs,reused)=>{
   fs.contentReads=0;fs.commits.length=0;fs.confirms.length=0;fs.scanApproved=false;
   ui('download-extract').click();assert(skip.disabled,'Skip setting can change during extraction');
   await waitFor(()=>ui('download-stop').hidden,'Cache run did not finish');
   assert(!skip.disabled&&fs.contentReads===reads&&fs.commits.length===csvs,'Unexpected reads/commits: '+fs.contentReads+'/'+fs.commits.length+'; '+uiStatus());
   assert(fs.confirms.length===2&&fs.confirms[1].includes('('+reused+' reused)'),'Wrong reuse count or missing confirmation');
  };
  if(id==='score-multi-cache'||id==='score-glycan-cache'){
   const key=id==='score-glycan-cache'?'glycan-multi':'mixed-entity';
   const inputBefore=new Map(batch.files),zipBefore=new Map(results.files);
   skip.checked=true;
   await run(2,7,0);await checkChainReports(key);
   const firstCache=output.files.get(name),first=JSON.parse(await firstCache.text());
   assert(first.version===2&&first.archives.length===2,'Multi-chain cache has the wrong schema or archive count');
   for(const archive of first.archives)for(const row of archive.rows){
    const chains=JSON.parse(row._sequences);
    if(key==='glycan-multi')assert(chains.length===4&&chains.map(chain=>chain.id).join(';')==='A;B;C;D'&&row.n_chains===6&&row.chain_sequence_A==='NVTNAT'&&row.chain_length_E===''&&row.chain_length_F==='','Cache confused requested chains with output glycans');
    else{
     assert(chains.length===7&&chains.map(chain=>chain.id).join(';')==='A;B;C;D;E;F;G','Cache signature lost expanded IDs');
     assert(chains.map(chain=>chain.type).join(',')==='proteinChain,proteinChain,ligand,rnaSequence,ion,ion,dnaSequence'&&chains[2].sequence===null&&chains[4].sequence===null&&chains[5].sequence===null,'Cache signature lost copies, types or entity gaps');
    }
   }
   const reports=new Map();
   for(const file of fs.commits)reports.set(file,await (file.startsWith('all_scores')?output:results).files.get(file).text());
   const unchanged=async()=>{for(const [file,text] of reports)assert(await (file.startsWith('all_scores')?output:results).files.get(file).text()===text,'Cached multi-chain report changed: '+file)};
   await run(0,7,2);await unchanged();
   assert(output.files.get(name)===firstCache,'Pure multi-chain cache hit rewrote the cache');
   for(const damage of [row=>{delete row.chain_sequence_A},row=>{delete row.chain_length_D},row=>{row.chain_length_A=99},row=>{row.n_chains--}]){
    const broken=JSON.parse(await output.files.get(name).text());
    damage(broken.archives.find(archive=>archive.name.endsWith('folds_one.zip')).rows[0]);
    output.put(name,JSON.stringify(broken));
    await run(1,7,1);await unchanged();
   }
   const rebuilt=output.files.get(name);
   await run(0,7,2);await unchanged();await checkChainReports(key);
   assert(output.files.get(name)===rebuilt,'Rebuilt multi-chain cache was not reusable');
   for(const [file,value] of inputBefore)assert(batch.files.get(file)===value,'Cache changed an input: '+file);
   for(const [file,value] of zipBefore)assert(results.files.get(file)===value,'Cache changed a ZIP: '+file);
   assert(fs.writers.every(mode=>mode==='exclusive')&&ui('score-progress')?.hidden&&ui('score-progress-text')?.hidden,'Cache write/progress safety changed');
   assert(!state.errors.length&&state.transportCalls.length===0&&state.downloads.length===0&&state.bulkDownloads.length===0&&state.submits===0&&state.clones===0&&state.deletes===0&&state.nativeCheckboxClicks===0,'Cache reuse performed a website action');
   parent.postMessage({type:'af3-case-result',result:{passed:true,message:'Typed chains and output glycans survive ZIP/cache/CSV roundtrips; incomplete or inconsistent v2 rows reparse only their archive.'}},location.origin);
   return;
  }
  await run(2,7,0);assert(!output.files.has(name),'Opt-out created a cache');
  const original=await output.files.get('all_scores_all_models.csv').text();
  skip.checked=true;fs.rejectWrite=true;
  await run(2,0,0);assert(!output.files.has(name),'Cancelled extraction created a cache');
  fs.rejectWrite=false;
  await run(2,7,0);
  const firstCache=output.files.get(name);
  assert(firstCache&&fs.confirms[1].includes(name),'Cache was not created or not disclosed');
  const stale=JSON.parse(await firstCache.text());
  assert(stale.version===2,'New cache is not v2');
  // Keep valid metadata/new fields: ignoring the v1 tag would reuse poisoned ranks.
  stale.version=1;for(const archive of stale.archives)for(const row of archive.rows)row.ranking_score=-99;
  output.put(name,JSON.stringify(stale));
  await run(2,7,0);
  const rebuiltCache=output.files.get(name);
  assert(JSON.parse(await rebuiltCache.text()).version===2&&await output.files.get('all_scores_all_models.csv').text()===original,'Stale v1 cache was reused or leaked poisoned ranks');
  await run(0,7,2);
  assert(output.files.get(name)===rebuiltCache&&await output.files.get('all_scores_all_models.csv').text()===original,'Cache hit rewrote the cache or changed the report');
  results.put('folds_one.zip',bytes('two'));
  await run(1,7,1);
  assert((await table('all_scores_all_models.csv')).length===9&&await output.files.get('all_scores_all_models.csv').text()!==original,'Mixed run omitted cached rows or kept stale rows');
  results.files.delete('protein_B__1234.zip');
  await run(0,5,1);
  assert((await table('all_scores_all_models.csv')).length===5,'Deleted ZIP still reported');
  output.put(name,'{broken');fs.denyCache=true;
  await run(1,5,0);
  assert(await output.files.get(name).text()==='{broken'&&ui('log-body').textContent.includes('local parse cache was not saved'),'Failed cache write did not preserve the original cache or report the error');
  fs.denyCache=false;
  await run(1,5,0);assert(JSON.parse(await output.files.get(name).text()).archives.length===1,'Broken cache was not rebuilt');
  skip.checked=false;
  await run(1,5,0);
  assert(!state.errors.length&&state.transportCalls.length===0,'Unexpected error or website request: '+state.errors.join('; '));
  parent.postMessage({type:'af3-case-result',result:{passed:true,message:'v1 cache rejected; unchanged ZIPs skipped; changed, deleted and corrupt-cache cases preserve CSV integrity.'}},location.origin);
  return;
 }
 const inputBefore=new Map(batch.files),zipBefore=new Map([...results.files].filter(([name])=>name.endsWith('.zip')));
 manifestText=await batch.files.get('manifest.json').text();
 if(id==='score-lock')await new Promise(ready=>navigator.locks.request('af3-score-extraction',async()=>{ready();await new Promise(resolve=>fs.unlock=resolve)}));
 ui('download-extract').click();
 await waitFor(()=>ui('download-stop').hidden,'Extraction did not finish',60000);fs.unlock?.();
 const status=uiStatus();
 const chainSuccess=Object.hasOwn(chainCases,fixture);
 const success=chainSuccess||['score-extract','score-existing','score-reuse','score-buffered','score-reordered','score-stored','score-flat','score-missing-full','score-null-iptm','score-standalone','score-nested','score-unrelated-open','score-picker-default','score-duplicate-basenames','score-reentry','score-progress'].includes(id);
 if(id==='score-local-manifest'){
  const best=await table('all_scores.csv'),missing=await table('all_scores_missing.csv'),ix=key=>best[0].indexOf(key);
  assert(fs.commits.length===7&&best.length===3&&missing.length===1&&status.includes('missing manifest jobs: 0'),'Chosen folder own manifest was overridden by the opened parent: '+status);
  assert(best[1][ix('job')]==='protein_b'&&best[1][ix('in_fasta')]==='yes'&&best[2][ix('job')]==='protein_a','Own manifest order/membership was not preserved');
 }else if(chainSuccess){
  assert(fs.commits.length===7,'Wrong multi-chain CSV commit count: '+fs.commits+'; '+status);
  await checkChainReports(primary);
  assert((await table('all_scores_missing.csv')).length===2,'Multi-chain extraction changed manifest matching');
  assert(fs.confirms.length===2&&fs.confirms[0].includes('.zip'),'Missing multi-chain preview/write confirmation');
  assert(status.includes('2 ZIPs')&&status.includes('2 jobs')&&status.includes('8 models'),'Wrong multi-chain extraction summary: '+status);
 }else if(success){
  assert(fs.commits.length===(['score-nested','score-duplicate-basenames'].includes(id)?9:7),'Expected 7 CSV commits, got '+fs.commits+'; '+status);
  if(id==='score-buffered'){
   assert(fs.contentReads===2,'Expected one read per small ZIP, got '+fs.contentReads);
   assert(fs.streams===0,'Cached entries still open Blob streams: '+fs.streams);
   const logs=[...ui('log-body').querySelectorAll('[data-level=debug]')].filter(n=>n.textContent.includes('ZIP parsed'));
   assert(logs.length===2&&logs.every(n=>/File reads \(1\) took \d+ ms, inflate and CRC \d+ ms, JSON decode and parse \d+ ms, statistics \d+ ms/.test(n.textContent)),'Missing timings or ZIP tail not reused');
  }
  const best=await table('all_scores.csv'),all=await table('all_scores_all_models.csv'),missing=await table('all_scores_missing.csv');
  assert(best.length===3&&all.length===(['score-nested','score-duplicate-basenames'].includes(id)?13:9)&&missing.length===(standalone?1:2),'Wrong best/all/missing counts');
  const ix=key=>best[0].indexOf(key);
  assert(best[1][ix('job')]==='protein_a'&&best[1][ix('fasta_header')]===(standalone?'':'protein_A')&&best[1][ix('ranking_score')]==='0.95'&&best[1][ix('model')]==='0'&&best[1][ix('source_zip')]===(id==='score-duplicate-basenames'?'nested/folds_one.zip':id==='score-nested'?'nested/extra.zip':reused||standalone?'protein_B__1234.zip':'results/protein_B__1234.zip'),'Wrong global best selection or manifest order');
  if(standalone)assert(best[1][ix('in_fasta')]===''&&status.includes('missing manifest jobs: —'),'Standalone output invented manifest membership or missing counts');
  assert(best[2][ix('job')]==='protein_b'&&best[2][ix('ranking_score')]==='0.9','Wrong second global best');
  assert(best[1][ix('peptide')]==='GAVLIPFYW'&&best[1][ix('n_chains')]==='2'&&Number(best[1][ix('pae_inter_mean')])===4.5,'Missing sequence/PAE metrics');
  const one=await table('folds_one_scores_best.csv'),pairs=await table('folds_one_scores_pairs.csv');
  assert(one[1][one[0].indexOf('job')]==='protein_b'&&one[2][one[0].indexOf('model')]==='1'&&pairs.length===9,'Wrong per-ZIP best or directed pair rows');
  if(id==='score-reordered'){
   assert(one[1][one[0].indexOf('model')]==='0','Physical order changed the winner of a tie');
   assert(one[1][one[0].indexOf('short_peptide')]==='GAVLIPFYW'&&one[1][one[0].indexOf('pae_inter_mean')]==='4.5','Request or details after a summary were not linked');
   assert(pairs.slice(1).map(row=>row.slice(0,2).join('/')).join(',')==='protein_a/0,protein_a/0,protein_a/1,protein_a/1,protein_b/0,protein_b/0,protein_b/1,protein_b/1','Pair CSV did not preserve filename order');
  }
  if(id==='score-missing-full')assert(one[1][one[0].indexOf('n_tokens')]==='','Missing full-data file fabricated structural metrics');
  if(id==='score-null-iptm')assert(one[1][one[0].indexOf('iptm')]==='','Null ipTM was converted to a score');
  assert(fs.confirms.length===2&&fs.confirms[0].includes('.zip'),'Missing folder-preview confirmation before extraction');
  if(id==='score-existing')assert(fs.confirms[1].includes('all_scores.csv')&&fs.confirms[1].includes('overwrite'),'Replacement confirmation omitted the existing filename');
  assert(status.includes(['score-nested','score-duplicate-basenames'].includes(id)?'3 ZIPs':'2 ZIPs')&&status.includes('2 jobs')&&status.includes(['score-nested','score-duplicate-basenames'].includes(id)?'12 models':'8 models'),'Wrong extraction summary: '+status);
 }else{
  const partial=id==='score-partial'||id==='score-stop-close';
  if(id!=='score-output-change')assert(fs.commits.length===(partial?1:0),'False partial/success count '+fs.commits+'; '+status);
  if(id==='score-output-change')assert(await output.files.get('all_scores.csv').text()==='new external CSV','Overwrote a concurrently changed output');
  if(['score-cancel','score-write-denied','score-close-denied','score-stop-write'].includes(id))assert(await output.files.get('all_scores.csv').text()==='old CSV sentinel','Failed write overwrote old CSV');
  assert(!status.includes('Saved 7 CSV'),'Failure reported full success');
  if(id==='score-mismatched-ids'||id==='score-mismatched-count')assert(status.includes('Invalid AlphaFold score JSON or dimensions')&&fs.confirms.length===1&&fs.contentReads>=1&&fs.writers.length===0,'Request/summary mismatch wrote files or failed for another reason: '+status);
  if(id==='score-crc'||id.startsWith('score-deflate-'))assert(status.includes('CRC-mismatched ZIP')&&fs.confirms.length===1,'Invalid stream reached write confirmation or failed for another reason: '+status);
  if(id==='score-stop-inflate')assert(fs.stoppedInStream&&fs.confirms.length===1,'Did not stop during decompression');
  if(partial)assert(status.includes('Saved 1 CSV'),'Partial close count missing');
  if(id==='score-stop-cleanup-failure')assert(status.includes('Could not remove'),'Cleanup failure was masked as a cancellation');
  if((id.startsWith('score-stop')&&id!=='score-stop-cleanup-failure')||id==='score-cancel'||id==='score-picker-cancel'||id==='score-scan-cancel'||id==='score-picker-stop')assert(/cancel|stop/i.test(status),'Cancellation not reported');
  const csvNames=[...batch.files.keys(),...results.files.keys()].filter(name=>name.endsWith('.csv'));
  assert(csvNames.every(name=>name==='all_scores.csv'||fs.commits.includes(name)||id.includes('cleanup-failure')),'Uncommitted placeholders remain');
 }
 for(const [name,file] of inputBefore)if(!name.endsWith('.csv')&&!(name==='manifest.json'&&id==='score-manifest-change'))assert(batch.files.get(name)===file,'Input changed: '+name);
 for(const [name,file] of zipBefore)if(id!=='score-preview-change')assert(results.files.get(name)===file,'ZIP changed: '+name);
 assert(fs.pickers===(id==='score-no-picker'?0:reused&&id!=='score-reuse-no-picker'?2:1),'Extraction did not always open its own picker: '+fs.pickers);
 if(id==='score-reuse')assert(fs.options[1].startIn===results,'Authorized results was not the suggested folder');
 if(id==='score-scan-cancel')assert(fs.contentReads===0&&fs.commits.length===0&&fs.confirms.length===1,'Scan cancellation parsed ZIPs or wrote CSVs');
 if(id==='score-nested')assert(fs.confirms[0].includes('nested/')&&fs.confirms[0].includes('nested/extra.zip')&&results.dirs.get('nested').files.has('extra_scores_best.csv'),'Nested tree preview or beside-ZIP CSV output missing');
 if(id==='score-duplicate-basenames')assert(results.files.has('folds_one_scores_best.csv')&&results.dirs.get('nested').files.has('folds_one_scores_best.csv'),'Same ZIP basenames in different folders collided');
 if(id==='score-preview-change')assert(fs.contentReads===0&&fs.commits.length===0&&status.includes('changed'),'Changed preview inputs were parsed or written');
 if(id==='score-picker-default'){
  const beforeCount=fs.pickers;fs.contentReads=0;fs.scanApproved=false;
  window.confirm=message=>{fs.confirms.push(message);return false};
  ui('download-extract').click();await waitFor(()=>ui('download-stop').hidden,'Second chooser did not finish');
  assert(fs.pickers===beforeCount+1&&fs.options.at(-1).startIn===results,'Second invocation skipped chooser or lost the last chosen directory');
  assert(fs.contentReads===0,'Second preview cancellation read ZIP contents');
 }
 if(id==='score-local-manifest-invalid')assert(fs.commits.length===0&&fs.contentReads===0&&status.includes('associated manifest.json is invalid'),'Invalid own manifest silently fell back to parent');
 if(id.includes('cleanup-failure'))assert(status.includes('Could not remove')&&status.includes('folds_one_scores_best.csv'),'Failed cleanup did not report the exact placeholder');
 if(id==='score-picker-stop')assert(fs.contentReads===0&&fs.confirms.length===0,'Stop during folder choice proceeded to preview or content reads');
 assert(ui('score-progress')?.hidden&&ui('score-progress-text')?.hidden,'Progress remained active after completion, failure or cancellation');
 if(id==='score-progress')assert(fs.progress.scan>0&&fs.progress.reads.includes(0)&&fs.progress.reads.includes(1)&&fs.progress.writes.join(',')==='0,1,2,3,4,5,6','Missing extraction stage progression');
 const logRows=[...ui('log-body').querySelectorAll('[data-level]')];
 if(success||id==='score-local-manifest'){
  assert(logRows.some(n=>n.dataset.level==='info'&&n.textContent.includes('scanned')&&n.textContent.includes('ZIPs')),'Directory scan summary is missing from INFO logs');
  assert(logRows.some(n=>n.dataset.level==='debug'&&n.textContent.includes('ZIP parsed')&&n.textContent.includes('models')&&n.textContent.includes('ms')),'ZIP parse details/timing are missing from DEBUG logs');
  assert(logRows.filter(n=>n.dataset.level==='info'&&n.textContent.includes('CSV committed')).length===fs.commits.length,'Committed-CSV logs disagree with actual closed files');
 }
 if(['score-cancel','score-picker-cancel','score-picker-stop','score-scan-cancel','score-stop-read','score-stop-inflate','score-stop-write','score-stop-close'].includes(id))assert(logRows.some(n=>n.dataset.level==='warn'&&/cancel|stop/i.test(n.textContent))&&!logRows.some(n=>n.dataset.level==='error'),'Normal stop/cancellation logged as an error');
 if(id.includes('cleanup-failure'))assert(logRows.some(n=>n.dataset.level==='error'&&n.textContent.includes('Could not remove')),'Cleanup failure did not reach ERROR logs');
 assert(fs.writers.every(mode=>mode==='exclusive'),'Non-exclusive CSV writer');
 assert(state.transportCalls.length===0&&state.downloads.length===0&&state.bulkDownloads.length===0&&state.submits===0&&state.clones===0&&state.deletes===0&&state.nativeCheckboxClicks===0,'Extraction performed a website action');
 assert(state.errors.length===0,state.errors.join('; '));
 parent.postMessage({type:'af3-case-result',result:{passed:true,message:status}},location.origin);
})().catch(error=>parent.postMessage({type:'af3-case-result',result:{passed:false,message:error.message}},location.origin));
</script>'''
CASE = CASE.replace('__FIXTURES__', json.dumps(FIXTURES)).replace('__CHAIN_FIXTURES__', json.dumps(list(CHAIN_FIXTURES)))
SCENARIOS = [
    'score-single-chain', 'score-three-chain', 'score-repeated-copy', 'score-mixed-entity', 'score-missing-request',
    'score-mismatched-ids', 'score-mismatched-count', 'score-multi-cache',
    'score-glycosylated', 'score-glycan-multi', 'score-glycan-copy', 'score-glycan-cache',
    'score-cache', 'score-progress', 'score-buffered', 'score-reordered', 'score-local-manifest', 'score-local-manifest-invalid', 'score-cleanup-failure', 'score-stop-cleanup-failure', 'score-picker-stop', 'score-reentry', 'score-preview-change', 'score-duplicate-basenames', 'score-standalone', 'score-nested', 'score-unrelated-open', 'score-scan-cancel', 'score-picker-default', 'score-extract', 'score-stored', 'score-flat', 'score-reuse', 'score-reuse-no-picker', 'score-existing', 'score-cancel',
    'score-picker-cancel', 'score-picker-denied', 'score-no-picker', 'score-no-decompressor',
    'score-missing-results', 'score-bad-manifest', 'score-empty', 'score-corrupt', 'score-crc',
    'score-deflate-crc', 'score-deflate-short', 'score-deflate-long', 'score-deflate-truncated', 'score-deflate-extra', 'score-stop-inflate',
    'score-encrypted', 'score-zip64', 'score-local-name', 'score-traversal', 'score-duplicate', 'score-bzip',
    'score-bad-json', 'score-bad-summary', 'score-bad-full', 'score-missing-full', 'score-null-iptm',
    'score-stop-read', 'score-stop-write', 'score-stop-close', 'score-write-denied', 'score-close-denied',
    'score-partial', 'score-lock', 'score-manifest-change', 'score-output-change',
]


def main():
    harness = runpy.run_path(str(Path(__file__).with_name('test_submission.py')))
    runner = harness['main']
    runner.__globals__.update(CASE=CASE, SCENARIOS=SCENARIOS, PAGE=harness['PAGE'])
    os.environ['AF_TEST_CASES'] = os.environ.get('AF_SCORE_TEST_CASES', ','.join(SCENARIOS))
    runner()


if __name__ == '__main__':
    main()
