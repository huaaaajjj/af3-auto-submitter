"""Account-free browser tests for date selection and native checkbox application.

The script may scan pages and apply reviewed website selections. It must never
activate a download menu item, click a download button, or transfer a file.
Menu-identity cases may open More options solely to read its Open results link.
Only explicit
manual-native scenarios click synthetic website Download controls afterward.
AF_DOWNLOAD_TEST_CASES selects comma-separated scenarios.
"""

import os
from pathlib import Path
import runpy


CASE = r'''<!doctype html><meta charset="utf-8"><title>Synthetic AF3 selection fixture</title>
<style>
body{font:14px sans-serif}gdm-af-history,gdm-af-request,mat-paginator,mat-chip-option,mat-option{display:block}mat-select{display:inline-block}
button,input{margin:4px}td,th{padding:8px}mat-icon{display:inline-block}
</style>
<gdm-af-request><div class="points">Remaining jobs: 30</div></gdm-af-request>
<gdm-af-history>
<input placeholder="Search History" id="history-search">
<div role="tablist" id="filters">
 <mat-chip-option><button role="option" aria-selected="true" id="completed-filter"><span>Completed</span></button></mat-chip-option>
 <mat-chip-option><button role="option" aria-selected="false" id="draft-filter"><span>Saved draft</span></button></mat-chip-option>
 <mat-chip-option><button role="option" aria-selected="false" id="failed-filter"><span>Failed</span></button></mat-chip-option>
 <mat-chip-option><button role="option" aria-selected="false" id="progress-filter"><span>In progress</span></button></mat-chip-option>
 <mat-chip-option><button role="option" aria-selected="false" id="examples-filter"><span>Examples</span></button></mat-chip-option>
</div>
<div id="native-selection"></div>
<table class="mat-mdc-table">
<thead><tr><th class="mat-column-selected"><input type="checkbox" aria-label="Select all"></th>
<th class="mat-column-status"></th><th class="mat-column-name">Name</th><th class="mat-column-date">Modified</th><th class="mat-column-options"></th></tr></thead>
<tbody id="rows"></tbody></table>
<mat-paginator><select aria-label="Items per page"><option value="2" selected>2</option><option value="20">20</option><option value="25">25</option><option value="100">100</option></select>
<button class="mat-mdc-paginator-navigation-first" aria-label="First page">First</button>
<button class="mat-mdc-paginator-navigation-previous" aria-label="Previous page">Previous</button>
<span class="mat-mdc-paginator-range-label" id="page-range"></span>
<button class="mat-mdc-paginator-navigation-next" aria-label="Next page">Next</button>
<button class="mat-mdc-paginator-navigation-last" aria-label="Last page">Last</button></mat-paginator>
</gdm-af-history>
<div id="overlay"></div><div id="notices"></div>
<script>
'use strict';
const id=new URLSearchParams(location.search).get('id');
// Case iframes share storage; start locale-dependent assertions in Chinese.
localStorage.setItem('af3-dev-panel-language','zh');
const officialLinks=id.startsWith('download-official-links')||id==='download-individual-official-links';
const menuIdentity=id.startsWith('download-menu-')||id.startsWith('download-individual-menu');
const dateScan=id.startsWith('download-menu-date-');
const sizeScan=id.startsWith('download-page-size-');
const applyRange=id.startsWith('download-menu-apply-')||id==='download-individual-menu-apply-range';
const failedMenuCases=['download-menu-stop-before-binding','download-menu-missing','download-menu-conflict','download-menu-foreign','download-menu-malformed','download-menu-collision','download-menu-stop','download-menu-context','download-menu-account','download-menu-row-replaced','download-menu-busy','download-menu-preopened','download-menu-takeover','download-menu-panel-replaced','download-menu-owner-changed'];
const invalidLinkCases=['download-official-links-foreign','download-official-links-non-http','download-official-links-malformed','download-official-links-collision','download-official-links-ambiguous-row'];
if(id==='download-account-change'||id==='download-account-queue'||id==='download-menu-account')window.WIZ_global_data={oPEP7c:'first@example.com'};
const restore=new URLSearchParams(location.search).get('restore');
const formatKey='af3-dev-panel-download-format';
if(id==='download-format-default')localStorage.setItem(formatKey,'unsupported-format');
if(id==='download-format-persistence'&&!restore)localStorage.removeItem(formatKey);
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const root=()=>document.getElementById('af3-dev-panel')?.shadowRoot;
const ui=name=>root()?.getElementById('af3-'+name)||document.getElementById('af3-'+name);
const assert=(value,message)=>{if(!value)throw Error(message)};
async function until(read,timeout=15000){const end=Date.now()+timeout;while(Date.now()<end){if(read())return;await pause(30)}throw Error('Timed out: '+(ui('download-status')?.textContent||''))}
const state={page:0,pages:[],sizeChanges:[],navigation:[],paginationSizes:[],sizePending:false,earlySizeNavigation:false,downloads:[],menus:[],bulkDownloads:[],rowOpens:0,submits:0,clones:0,deletes:0,confirms:0,nativeCheckboxClicks:0,nativeInputChanges:0,nativeClears:0,errors:[],transportCalls:[],selected:new Set(),visited:[],readiness:[],changes:0,stopTriggered:false,phase:'idle'};
window.__af3PrivateTabCalls=[];
window.GM_openInTab=(url,options)=>{window.__af3PrivateTabCalls.push({url,options});return {closed:false,close(){}}};
let manualActions=0,manualRecords=0;
window.confirm=()=>{state.confirms++;if(id==='download-confirm-context-change')setFilter('draft');return id!=='download-cancel-apply'};
window.alert=()=>{};
window.addEventListener('error',event=>state.errors.push(event.message));
window.addEventListener('unhandledrejection',event=>state.errors.push(String(event.reason)));
for(const name of ['fetch','GM_xmlhttpRequest','GM_download'])window[name]=()=>{state.transportCalls.push(name);throw Error('Script attempted independent '+name)};
XMLHttpRequest.prototype.open=function(){state.transportCalls.push('XMLHttpRequest');throw Error('Script attempted independent XMLHttpRequest')};
navigator.sendBeacon=()=>{state.transportCalls.push('sendBeacon');throw Error('Script attempted independent sendBeacon')};
URL.createObjectURL=()=>{state.transportCalls.push('createObjectURL');throw Error('Script created a download URL')};
document.addEventListener('click',event=>{if(event.target.matches('input[type="checkbox"]'))state.nativeCheckboxClicks++},true);
const jobs=[
 {id:'newer',name:'outside_newer',modified:'2026-11-14 00:00'},
 {id:'end-late',name:'same_name',modified:'2026-11-13 23:59'},
 {id:'end-early',name:'same_name',modified:'2026-11-13 00:00'},
 {id:'start-late',name:'start_late',modified:'2026-11-12 23:59'},
 {id:'start-early',name:'start_early',modified:'2026-11-12 00:00'},
 {id:'older',name:'outside_older',modified:'2026-11-11 23:59'}
];
if(id==='download-unknown-date')jobs[3]={...jobs[3],modified:'unknown'};
if(officialLinks||menuIdentity||['download-duplicate','download-stable-ids'].includes(id))jobs[3]={...jobs[3],name:jobs[2].name,modified:jobs[2].modified};
if(id==='download-official-links-cross-page'||id==='download-menu-cross-page')jobs[2]={...jobs[2],name:jobs[1].name,modified:jobs[1].modified};
if(id==='download-calendar-invalid')jobs[3]={...jobs[3],modified:'2026-02-30 12:00'};
if(id==='download-clock-invalid')jobs[3]={...jobs[3],modified:'2026-11-12 24:00'};
if(id==='download-stable-collision')jobs[3]={...jobs[3],id:jobs[2].id};
if(applyRange||['download-preselection','download-menu-preselection','download-cancel-apply','download-clear-failure','download-confirm-context-change','download-individual-preselection'].includes(id)){state.selected.add('older');state.selected.add('hidden-old-selection')}
if(id==='download-over-fifty')jobs.splice(0,jobs.length,...Array.from({length:51},(_,index)=>({id:'many-'+index,name:'batch_'+index,modified:'2026-11-13 12:00'})));
if(applyRange)jobs.push(...Array.from({length:4},(_,index)=>({id:'old-tail-'+index,name:'old_tail_'+index,modified:'2026-11-10 12:00'})));
if(id==='download-menu-apply-ascending'){jobs.reverse();document.querySelector('th.mat-column-date').setAttribute('aria-sort','ascending')}
if(dateScan){
 document.querySelector('table').setAttribute('mat-table','');
 jobs.push(...Array.from({length:4},(_,index)=>({id:'old-tail-'+index,name:'old_tail_'+index,modified:'2026-11-10 12:00'})));
 if(id==='download-menu-date-aria')document.querySelector('th.mat-column-date').setAttribute('aria-sort','descending');
 if(id==='download-menu-date-ascending'){jobs.reverse();document.querySelector('th.mat-column-date').setAttribute('aria-sort','ascending')}
 if(['download-menu-date-name','download-menu-date-search','download-menu-date-generic'].includes(id)){
  const late=jobs.splice(2,3);jobs.push(...late);
  if(id==='download-menu-date-name')document.querySelector('th.mat-column-name').setAttribute('aria-sort','descending');
  if(id==='download-menu-date-search')document.getElementById('history-search').value='fixture query';
  if(id==='download-menu-date-generic')document.querySelector('table').removeAttribute('mat-table');
 }
 if(id==='download-menu-date-unknown')jobs[0].modified='unknown';
 if(id==='download-menu-date-disorder')[jobs[0],jobs[1]]=[jobs[1],jobs[0]];
 if(id==='download-menu-date-boundary')for(const [index,value] of [[1,'2026-11-08 23:59'],[2,'2026-11-08 12:00'],[3,'2026-11-08 00:00'],[4,'2026-11-07 23:59'],[5,'2026-11-06 00:00']])jobs[index].modified=value;
 if(id==='download-menu-date-boundary')for(const job of jobs.slice(6))job.modified='2026-11-05 12:00';
}
let fillerIndex=0;
const fillers=(count,modified='2020-02-01 00:00')=>Array.from({length:count},()=>({id:'filler-'+(++fillerIndex),name:'outside_filler_'+fillerIndex,modified,filler:true}));
// ponytail: preserve jobs[] indices; filler IDs avoid hundreds of menu lookups.
const visibleJobs=[];
if(id==='download-page-size-last-page'){
 visibleJobs.push(...Array.from({length:250},(_,index)=>({id:'last-page-'+index,name:'last_page_'+index,modified:'2026-11-13 12:00',filler:true})));
}else if(dateScan){
 // Outside-range rows cannot split matching dates without breaking descending order.
 visibleJobs.push(...fillers(100,'2026-11-14 00:00'),...jobs,...fillers(200));
}else{
 const groupSize=id==='download-over-fifty'?20:2;
 for(let index=0;index<jobs.length;index+=groupSize){
  if(index)visibleJobs.push(...fillers(100-groupSize));
  visibleJobs.push(...jobs.slice(index,index+groupSize));
 }
}
let pageSize=id==='download-page-size-already'?100:id==='download-over-fifty'?20:sizeScan?25:2;
const pageSelect=document.querySelector('mat-paginator select');pageSelect.value=String(pageSize);
let pageControl=pageSelect;
const sizeValue=()=>pageControl.tagName==='SELECT'?pageControl.value:pageControl.querySelector('.mat-mdc-select-value').textContent.trim();
function reflowPages(){state.pages=Array.from({length:Math.ceil(visibleJobs.length/pageSize)},(_,index)=>visibleJobs.slice(index*pageSize,(index+1)*pageSize))}
reflowPages();
if(id==='download-reset-first')state.page=200/pageSize;
if(id==='download-menu-date-reset')state.page=state.pages.length-1;
if(id==='download-page-size-last-page')state.page=state.pages.length-1;
const submissionStatuses=[];
let closedIdentityMenus=0;
function showIdentityMenu(button,job){
 const panel=document.createElement('div');panel.id='native-menu-'+state.menus.length;panel.setAttribute('role','menu');panel.tabIndex=-1;
 const bind=()=>{if(panel.isConnected){button.setAttribute('aria-expanded','true');button.setAttribute('aria-controls',panel.id)}};
 const close=()=>{
  if(button.getAttribute('aria-controls')!==panel.id)return;
  button.setAttribute('aria-expanded','false');button.removeAttribute('aria-controls');panel.remove();closedIdentityMenus++;
  if(id==='download-menu-replaced-before-click'&&state.phase==='active'&&job.id==='end-late'&&!state.stopTriggered){
   state.stopTriggered=true;job.publicId='replacement-job';renderRows();
  }
 };
 panel.onkeydown=event=>{if(event.key==='Escape'){event.stopPropagation();close()}};
 const addLink=()=>{
  if(!panel.isConnected||id==='download-menu-missing')return;
  const result=document.createElement('a');result.setAttribute('role','menuitem');result.textContent='Open results';
  const jobId=id==='download-menu-collision'&&job.id==='start-late'?'end-early':job.publicId||job.id;
  result.href=(id==='download-menu-foreign'?'https://unrelated.invalid':'')+'/fold/'+jobId;
  if(id==='download-menu-malformed')result.href='/fold/'+jobId+'%2Fwrong';
  result.onclick=event=>{event.preventDefault();state.rowOpens++};panel.append(result);
  if(id==='download-menu-equivalent'){const extra=result.cloneNode(true);extra.href=location.origin+'/fold/'+jobId+'/0';extra.onclick=result.onclick;panel.append(extra)}
  if(id==='download-menu-conflict'){const extra=result.cloneNode(true);extra.href='/fold/conflicting-job';extra.onclick=result.onclick;panel.append(extra)}
 };
 const download=document.createElement('a');download.href='/_/v2/folds/'+job.id+'/folds.zip';download.setAttribute('download','');download.setAttribute('role','menuitem');download.textContent='Download';download.onclick=event=>{event.preventDefault();state.downloads.push(job.id)};panel.append(download);
 for(const [label,key] of [['Clone and reuse','clones'],['Delete','deletes']]){const action=document.createElement('button');action.textContent=label;action.onclick=()=>state[key]++;panel.append(action)}
 document.getElementById('overlay').append(panel);
 if(id==='download-menu-aria-delayed'||id==='download-menu-stop-before-binding')setTimeout(bind,80);else bind();
 const first=state.menus.length===1;
 if(first&&id==='download-menu-stop-before-binding')setTimeout(()=>ui('download-stop').click(),10);
 if(first&&['download-menu-stop','download-menu-context','download-menu-account','download-menu-row-replaced','download-menu-takeover','download-menu-panel-replaced','download-menu-owner-changed'].includes(id))setTimeout(()=>{
  if(id==='download-menu-stop')ui('download-stop').click();
  else if(id==='download-menu-context')setFilter('draft');
  else if(id==='download-menu-account')window.WIZ_global_data.oPEP7c='second@example.com';
  else if(id==='download-menu-row-replaced')renderRows();
  else if(id==='download-menu-panel-replaced'){
   const user=panel.cloneNode(true);user.dataset.userOwned='true';user.textContent='User menu';panel.replaceWith(user);closedIdentityMenus++;
  }else if(id==='download-menu-owner-changed'){
   const user=document.createElement('button');user.setAttribute('aria-expanded','true');user.setAttribute('aria-controls',panel.id);document.body.append(user);
   panel.dataset.userOwned='true';panel.onkeydown=()=>{state.userMenuEvents=(state.userMenuEvents||0)+1};
  }else{close();const user=document.createElement('div');user.id='user-owned-menu';user.setAttribute('role','menu');user.textContent='User menu';document.getElementById('overlay').append(user)}
 },10);
 setTimeout(addLink,first&&failedMenuCases.includes(id)?60:id==='download-menu-delayed'?80:0);
}
function recordReadiness(){const text=ui('download-ready-text')?.textContent;if(text)state.readiness.push(text);const top=ui('status-text')?.textContent;if(top)submissionStatuses.push(top)}
function nativeCheckbox(jobId){return Array.from(document.querySelectorAll('tbody tr')).find(row=>row.dataset.fixtureJob===jobId)?.querySelector('.mat-column-selected input')}
function setFilter(name){for(const element of document.querySelectorAll('#filters button'))element.setAttribute('aria-selected',String(element.id===name+'-filter'))}
for(const element of document.querySelectorAll('#filters button'))element.onclick=()=>{
 if(id==='download-examples-filter')element.setAttribute('aria-selected',String(element.getAttribute('aria-selected')!=='true'));
 else setFilter(element.id.replace('-filter',''));
};
function renderNativeSelection(){
 const target=document.getElementById('native-selection');target.replaceChildren();
 for(const row of document.querySelectorAll('tbody tr')){const checkbox=row.querySelector('.mat-column-selected input');if(checkbox)checkbox.checked=state.selected.has(row.dataset.fixtureJob)}
 if(!state.selected.size)return;
 const row=document.createElement('div');row.className='row';
 const clear=document.createElement('button');clear.setAttribute('aria-label','Clear selection');
 const close=document.createElement('mat-icon');close.textContent='close';clear.append(close);
 clear.onclick=()=>{state.nativeClears++;if(id!=='download-clear-failure')state.selected.clear();renderNativeSelection()};row.append(clear);
 row.append(document.createTextNode(id==='download-menu-apply-no-count'?' Selection active ':' '+state.selected.size+' selected '));
 const right=document.createElement('div');right.className='right';row.append(right);
 const download=document.createElement('button');download.className='download-button';download.textContent='Download';download.disabled=state.selected.size>50;
 download.onclick=()=>{
  const selection=[...state.selected];state.bulkDownloads.push(selection);state.downloads.push(...selection);
  if(id==='download-manual-native-save'){
   const anchor=document.createElement('a');anchor.href='data:application/zip;base64,UEsFBgAAAAAAAAAAAAAAAAAAAAAAAA==';anchor.download='official-manual.zip';document.body.append(anchor);anchor.click();anchor.remove();
  }
 };right.append(download);
 const remove=document.createElement('button');remove.className='delete-button';remove.textContent='Delete';remove.onclick=()=>state.deletes++;right.append(remove);
 const clone=document.createElement('button');clone.textContent='Clone and reuse';clone.onclick=()=>state.clones++;right.append(clone);
 target.append(row);
}
function nativeSelectionChanged(job,checkbox){
 if(id==='download-delayed-count'&&!state.delayedCount){
  state.delayedCount=true;
  setTimeout(()=>nativeSelectionChanged(job,checkbox),180);return;
 }
 state.nativeInputChanges++;checkbox.checked?state.selected.add(job.id):state.selected.delete(job.id);renderNativeSelection();recordReadiness();
 if(id==='download-menu-apply-extra-selection'&&state.phase==='active'&&!state.stopTriggered){state.stopTriggered=true;state.selected.add('old-tail-0');renderNativeSelection()}
 if(id==='download-menu-rerender'||id==='download-individual-menu-rerender'){state.rerenders=(state.rerenders||0)+1;renderRows()}
 if(id==='download-menu-replaced-after-click'&&state.phase==='active'&&job.id==='end-late'&&!state.stopTriggered){
  state.stopTriggered=true;job.publicId='replacement-job';renderRows();return;
 }
 if(id==='download-individual-stop-next'&&state.phase==='next'&&!state.stopTriggered){state.stopTriggered=true;setTimeout(()=>ui('download-stop').click(),10);return}
 if(state.phase!=='active'||state.stopTriggered)return;
 if(['download-stop-apply','download-stop-restart','download-apply-native-change','download-apply-context-change','download-apply-metadata-change','download-apply-offpage-metadata-change'].includes(id)){
  state.stopTriggered=true;
  setTimeout(()=>{
   if(id==='download-apply-native-change')nativeCheckbox('newer')?.click();
   else if(id==='download-apply-context-change')setFilter('draft');
   else if(id==='download-apply-metadata-change'||id==='download-apply-offpage-metadata-change'){jobs[id==='download-apply-metadata-change'?1:2].modified='2026-11-13 22:59';renderRows()}
   else ui('download-stop').click();
  },10);
 }
}
function renderRows(){
 state.visited.push(state.page);const body=document.getElementById('rows');
 if(!body)return; // Empty native history omits the table, including during size reflow.
 body.replaceChildren();
 for(const job of state.pages[state.page]){
  const row=document.createElement('tr');row.className='mat-mdc-row';row.dataset.fixtureJob=job.id;
  if(job.filler||['download-stable-ids','download-stable-collision','download-changed-metadata'].includes(id))row.setAttribute('data-job-id',job.id);
  const select=document.createElement('td');select.className='mat-column-selected';
  const wrapper=document.createElement('mat-checkbox');wrapper.className='mat-mdc-checkbox';
  const checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.className='mdc-checkbox__native-control';checkbox.checked=state.selected.has(job.id);
  if((id==='download-partial-error'||state.failNext)&&job.id==='end-early')checkbox.disabled=true;
  checkbox.onclick=event=>event.stopPropagation();checkbox.onchange=()=>nativeSelectionChanged(job,checkbox);wrapper.append(checkbox);select.append(wrapper);
  const statusCell=document.createElement('td');statusCell.className='mat-column-status';
  const status=document.createElement('mat-icon');status.textContent='check_circle';status.setAttribute('aria-label','Completed');statusCell.append(status);
  const name=document.createElement('td');name.className='mat-column-name';name.textContent=job.name;
  const modified=document.createElement('td');modified.className='mat-column-date';modified.textContent=job.modified;
  const options=document.createElement('td');options.className='mat-column-options';
  const menu=document.createElement('button');menu.className='mat-mdc-menu-trigger'+(menuIdentity?' fold-actions':'');menu.setAttribute('aria-label','More options');
  if(menuIdentity){menu.setAttribute('aria-haspopup','menu');menu.setAttribute('aria-expanded','false')}
  const icon=document.createElement('mat-icon');icon.textContent='more_vert';menu.append(icon);options.append(menu);
  menu.onclick=event=>{event.stopPropagation();if(menuIdentity&&menu.getAttribute('aria-expanded')==='true'){document.getElementById(menu.getAttribute('aria-controls'))?.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));return}state.menus.push(job.id);if(menuIdentity){showIdentityMenu(menu,job);return}const download=document.createElement('a');download.textContent='Download';download.href='data:application/zip;base64,UEsFBgAAAAAAAAAAAAAAAAAAAAAAAA==';download.setAttribute('role','menuitem');download.onclick=event=>{event.preventDefault();state.downloads.push(job.id)};document.getElementById('overlay').replaceChildren(download)};
  row.append(select,statusCell,name,modified,options);body.append(row);row.onclick=()=>state.rowOpens++;
  if(officialLinks&&!job.filler){
   const link=document.createElement('a');
   const jobId=id==='download-official-links-collision'&&job.id==='start-late'?'end-early':job.id;
   const path='/fold/'+jobId;
   const variants=[path,location.origin+path,'fold/'+jobId,'//'+location.host+path,path+'/0?view=results#model',path+'/'];
   link.href=id==='download-official-links'?path:variants[(state.visited.length+jobs.indexOf(job))%variants.length];
   if(id==='download-official-links-absolute')link.href=location.origin+path;
   if(id==='download-official-links-foreign')link.href='https://unrelated.invalid'+path;
   if(id==='download-official-links-non-http')link.href='javascript:void('+jobs.indexOf(job)+')';
   if(id==='download-official-links-malformed')link.href=['/fold/'+job.id+'%ZZ','/fold/'+job.id+'%2Fbad','/fold/'+job.id+'%5Cbad','/fold/'][jobs.indexOf(job)%4];
   // Direct-link variant; real Material rows can omit this link entirely.
   row.append(link);
   if(id==='download-official-links-ambiguous-row'&&job.id==='end-early'){
    const extra=document.createElement('a');extra.href='/fold/different-job';row.append(extra);
   }
  }
 }
 const first=document.querySelector('[aria-label="First page"]'),previous=document.querySelector('[aria-label="Previous page"]'),next=document.querySelector('[aria-label="Next page"]'),last=document.querySelector('[aria-label="Last page"]');
 first.disabled=previous.disabled=state.page===0;next.disabled=last.disabled=state.page===state.pages.length-1;
 document.getElementById('page-range').textContent=(state.page*pageSize+1)+' – '+Math.min(visibleJobs.length,state.page*pageSize+pageSize)+' of '+visibleJobs.length;
 renderNativeSelection();
}
function changePage(target){
 state.changes++;state.navigation.push(target);state.paginationSizes.push(pageSize);recordReadiness();
 if(state.sizePending)state.earlySizeNavigation=true;
 if(id==='download-stale-page')return;
 if(id==='download-menu-date-sort-change'&&target===1)document.querySelector('th.mat-column-date').setAttribute('aria-sort','ascending');
 if(id==='download-loading-page'||id==='download-loading-paginator'||id==='download-menu-date-loading'){
  const table=document.querySelector('gdm-af-history table'),paginator=document.querySelector('mat-paginator');
  const spinner=document.createElement('mat-spinner');spinner.style.cssText='display:block;width:20px;height:20px';
  if(id!=='download-loading-paginator'){table.before(spinner);table.remove();paginator.remove()}else paginator.replaceWith(spinner);
  setTimeout(()=>{id!=='download-loading-paginator'?spinner.replaceWith(table,paginator):spinner.replaceWith(paginator);state.page=target;renderRows()},350);return;
 }
 if(id==='download-loading-rows'){
  state.page=target;renderRows();
  document.querySelectorAll('#rows .mat-column-name,#rows .mat-column-date').forEach(cell=>cell.replaceChildren());
  setTimeout(renderRows,350);return;
 }
 if(id==='download-repeating-page'&&state.page===1&&target===2)target=0;
 const wait=['download-stop-scan','download-context-change','download-busy'].includes(id)?500:75;
 if(id==='download-stop-scan')setTimeout(()=>ui('download-stop').click(),80);
 if(id==='download-context-change')setTimeout(()=>setFilter('draft'),80);
 if(id==='download-busy')setTimeout(()=>{const start=ui('v20-btn');start.disabled=false;start.click()},80);
 setTimeout(()=>{state.page=target;renderRows()},wait);
}
function changePageSize(size){
 const target=Math.floor(state.page*pageSize/size);pageSize=size;state.sizeChanges.push(size);reflowPages();state.sizePending=true;
 setTimeout(()=>{state.page=target;renderRows();state.sizePending=false},id==='download-page-size-last-page'?1000:sizeScan?350:0);
 if(size===100&&id==='download-page-size-context')setTimeout(()=>{document.getElementById('history-search').value='changed during size refresh'},30);
 if(size===100&&id==='download-page-size-user-change')setTimeout(()=>{pageSelect.value='20';pageSelect.dispatchEvent(new Event('change',{bubbles:true}))},100);
}
pageSelect.onchange=()=>changePageSize(Number(pageSelect.value));
if(id==='download-page-size-native-missing')pageSelect.querySelector('[value="100"]').remove();
if(id.startsWith('download-page-size-material')){
 const value=document.createElement('span');value.className='mat-mdc-select-value';value.textContent=String(pageSize);
 pageControl=document.createElement('mat-select');pageControl.setAttribute('role','combobox');pageControl.setAttribute('aria-label','Items per page');pageControl.setAttribute('aria-expanded','false');pageControl.append(value);pageSelect.replaceWith(pageControl);
 const decoy=document.createElement('div');decoy.id='foreign-size-panel';decoy.setAttribute('role','listbox');
 const foreign=document.createElement('mat-option');foreign.setAttribute('role','option');foreign.textContent='100';foreign.onclick=()=>state.foreignOptionClicks=(state.foreignOptionClicks||0)+1;decoy.append(foreign);document.getElementById('overlay').append(decoy);
 pageControl.onclick=()=>{
  state.selectOpens=(state.selectOpens||0)+1;
  if(pageControl.getAttribute('aria-expanded')==='true'){document.getElementById('download-size-panel')?.remove();pageControl.setAttribute('aria-expanded','false');pageControl.removeAttribute('aria-controls');pageControl.removeAttribute('aria-owns');return}
  pageControl.setAttribute('aria-expanded','true');
  setTimeout(()=>{
   if(pageControl.getAttribute('aria-expanded')!=='true')return;
   const panel=document.createElement('div');panel.id='download-size-panel';panel.setAttribute('role','listbox');pageControl.setAttribute(id.endsWith('-owns')?'aria-owns':'aria-controls',panel.id);
   for(const text of ['25','100']){
    const option=document.createElement('mat-option');option.setAttribute('role','option');option.textContent=text;
    option.onclick=()=>{
     state.sizeOptionClicks=(state.sizeOptionClicks||0)+1;panel.remove();pageControl.setAttribute('aria-expanded','false');pageControl.removeAttribute('aria-controls');pageControl.removeAttribute('aria-owns');
     setTimeout(()=>{value.textContent=' '+text+' ';changePageSize(Number(text))},70);
    };panel.append(option);
   }
   document.getElementById('overlay').append(panel);
  },100);
 };
}
document.querySelector('[aria-label="First page"]').onclick=()=>changePage(0);
document.querySelector('[aria-label="Previous page"]').onclick=()=>changePage(Math.max(0,state.page-1));
document.querySelector('[aria-label="Next page"]').onclick=()=>changePage(Math.min(state.pages.length-1,state.page+1));
document.querySelector('[aria-label="Last page"]').onclick=()=>changePage(state.pages.length-1);
const selectAll=document.querySelector('thead input[type=checkbox]');selectAll.onclick=event=>event.stopPropagation();
selectAll.onchange=()=>{for(const job of state.pages[state.page])selectAll.checked?state.selected.add(job.id):state.selected.delete(job.id);renderNativeSelection()};
if(id==='download-noncompleted')setFilter('draft');
if(id==='download-examples-filter')document.getElementById('examples-filter').setAttribute('aria-selected','true');
renderRows();
if(id==='download-menu-busy'||id==='download-menu-preopened'){
 const user=document.createElement('div');user.id='user-owned-menu';user.setAttribute('role','menu');user.textContent='User menu';document.getElementById('overlay').append(user);
 if(id==='download-menu-preopened'){const trigger=document.querySelector('button.fold-actions');trigger.setAttribute('aria-expanded','true');trigger.setAttribute('aria-controls',user.id)}
}
if(id==='download-empty-history'||id==='download-empty-loading-history'){
 document.querySelector('table').remove();
 if(id==='download-empty-history')document.querySelector('mat-paginator').remove();
 else{document.getElementById('page-range').textContent='0 of 0';document.querySelectorAll('mat-paginator button').forEach(button=>button.disabled=true)}
 const empty=document.createElement('div');empty.className=id==='download-empty-history'?'no-results':'loading';empty.textContent='No jobs found with filters specified';document.querySelector('gdm-af-history').append(empty);
}
const reviewChecks=()=>Array.from(ui('download-results').querySelectorAll('input[type="checkbox"][data-job-key]'));
const selectedReview=()=>reviewChecks().filter(element=>element.checked);
function assertNoScriptDownload(){assert(state.downloads.length===manualRecords&&state.bulkDownloads.length===manualActions&&(menuIdentity||state.menus.length===0),'A script control triggered native download/menu action')}
function assertRemovedControls(){for(const name of ['download-save','download-run','download-web-controls','download-web-run','download-web-stop','download-location'])assert(!ui(name),'Removed script download control remains: '+name);assert(!root().textContent.includes('Saves separate ZIPs')&&!root().textContent.includes('已有同名文件跳过，不校验其内容'),'Removed ZIP-save help remains')}
function assertReviewUnavailable(){
 const message=ui('download-status').textContent;
 for(const name of ['download-all','download-clear']){
  const button=ui(name);button.dispatchEvent(new MouseEvent('click',{bubbles:true}));
  assert(ui('download-status').textContent===message,'Selection control masked the scan result: '+name);
  assert(button.disabled,'Selection control is enabled without completed results: '+name);
 }
}
function setFormat(value){ui('download-format').value=value;ui('download-format').dispatchEvent(new Event('change',{bubbles:true}));assert(ui('download-format').value===value,'Download format was not selectable: '+value)}
function assertAccountSwitchBlocked(){
 const login=ui('account-login');
 assert(login.disabled&&login.getAttribute('aria-disabled')==='true'&&!login.hasAttribute('href'),'Scan/application left an actionable account switch');
 const before=window.__af3PrivateTabCalls.length;
 login.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));
 assert(window.__af3PrivateTabCalls.length===before,'Scan/application opened an InPrivate tab');
}
async function scan(start='2026-11-12',end='2026-11-13'){
 ui('download-start').value=start;ui('download-end').value=end;
 ui('download-start').dispatchEvent(new Event('change',{bubbles:true}));ui('download-end').dispatchEvent(new Event('change',{bubbles:true}));
 ui('download-scan').click();if(id==='download-busy')assertAccountSwitchBlocked();await pause(60);await until(()=>!ui('download-scan').disabled);await pause(60);
 if(reviewChecks().length){
  assert(pageSize===100&&sizeValue()==='100'&&!state.sizePending,'Scan published results before the100-row list refreshed');
  assert(!state.earlySizeNavigation&&state.paginationSizes.every(size=>size===100),'Scan paginated before the100-row list refreshed');
 }
}
async function apply(){const size=sizeValue(),changes=state.sizeChanges.length;state.phase='active';ui('download-apply').click();if(id==='download-busy')assertAccountSwitchBlocked();await pause(50);await until(()=>!ui('download-scan').disabled);await pause(150);state.phase='idle';assert(sizeValue()===size&&state.sizeChanges.length===changes,'Apply/collect changed native page size');assertNoScriptDownload()}
async function next(){const size=sizeValue(),changes=state.sizeChanges.length;state.phase='next';ui('download-next').click();await pause(50);await until(()=>!ui('download-scan').disabled);await pause(150);state.phase='idle';assert(sizeValue()===size&&state.sizeChanges.length===changes,'Next/collect changed native page size');assertNoScriptDownload()}
async function manualNativeDownload(){
 assertNoScriptDownload();const ids=[...state.selected],confirms=state.confirms;
 const button=document.querySelector('button.download-button');assert(button&&!button.disabled,'Official Download is unavailable');
 button.click();await pause(100);
 assert(state.bulkDownloads.length===manualActions+1&&state.downloads.length===manualRecords+ids.length,'Manual native Download was blocked or duplicated');
 assert(state.bulkDownloads.at(-1).slice().sort().join(',')===ids.slice().sort().join(','),'Manual native Download used the wrong selection');
 manualActions++;manualRecords+=ids.length;assert(state.confirms===confirms,'Script intercepted manual native Download');assertNoScriptDownload();
}
function assertNativeIds(expected){assert([...state.selected].sort().join(',')===expected.slice().sort().join(','),'Wrong native selection: '+[...state.selected]+' expected '+expected)}
const rangeIds=['end-late','end-early','start-late','start-early'];
const queueText=()=>ui('download-queue')?.textContent||'';
const queueAt=(index,total)=>new RegExp('(?:^|\\D)'+index+'\\s*/\\s*'+total+'(?:\\D|$)').test(queueText());
function assertQueueAt(index,total){assert(queueAt(index,total),'Wrong individual queue position: '+queueText()+' expected '+index+'/'+total)}
async function assertInvalidNext(){
 await until(()=>ui('download-next').disabled);
 const clears=state.nativeClears,changes=state.nativeInputChanges;
 ui('download-next').disabled=false;await next();
 assert(state.nativeClears===clears&&state.nativeInputChanges===changes,'Invalidated queue still changed native checkboxes');
}
async function checkIndividual(){
 await scan();assert(reviewChecks().length===4,'Individual scan lost date matches');assertNoScriptDownload();
 if(id==='download-individual-subset')ui('download-results').querySelector('input[data-day="2026-11-13"]').click();
 if(id==='download-individual-menu-swap'){
  ui('download-clear').click();
  for(const jobId of ['end-early','start-late'])reviewChecks().find(input=>input.dataset.jobKey==='id:'+jobId).click();
 }
 await apply();
 const subset=id==='download-individual-subset',ids=id==='download-individual-menu-swap'?['end-early','start-late']:subset?['start-late','start-early']:rangeIds;
 assertNativeIds([ids[0]]);assertQueueAt(1,ids.length);
 assert(selectedReview().length===ids.length,'Individual Apply lost the reviewed queue');
 if(id==='download-individual-sequence'||id==='download-individual-official-links'||id==='download-individual-menu'||id==='download-individual-menu-rerender'||subset){
  for(let index=0;index<ids.length;index++){
   assertNativeIds([ids[index]]);assertQueueAt(index+1,ids.length);
   assert(selectedReview().length===ids.length,'Next changed the frozen review selection');
   if(!subset){await manualNativeDownload();await pause(250);assertNativeIds([ids[index]]);assertQueueAt(index+1,ids.length)}
   if(index+1<ids.length){
    assert(!ui('download-next').disabled,'Next was unavailable before the queue ended');
    await next();
   }
  }
  assert(ui('download-next').disabled,'Queue end allowed an extra Next');
  const changes=state.nativeInputChanges;ui('download-next').disabled=false;await next();
  assert(state.nativeInputChanges===changes,'Queue end repeated or advanced past the last task');
 }else if(id==='download-individual-preselection'){
  assert(state.nativeClears===1,'Individual Apply did not clear previous hidden native selection');
 }else if(id==='download-individual-repeat-apply'){
  await next();assertNativeIds([ids[1]]);assertQueueAt(2,ids.length);
  await apply();assertNativeIds([ids[0]]);assertQueueAt(1,ids.length);
 }else if(id==='download-individual-native-identity-swap'||id==='download-individual-menu-swap'){
  const clears=state.nativeClears,changes=state.nativeInputChanges;
  const swapped=id==='download-individual-menu-swap'?'start-late':'newer';
  state.selected.clear();state.selected.add(swapped);renderNativeSelection();
  await next();assertNativeIds([swapped]);
  assert(state.nativeClears===clears&&state.nativeInputChanges===changes,'Next cleared or replaced a silently changed native identity');
  assert(ui('download-next').disabled&&ui('download-queue').hidden,'Native identity mismatch did not invalidate the individual queue');
 }else if(id==='download-individual-stop-next'||id==='download-individual-error-next'){
  if(id==='download-individual-error-next')state.failNext=true;
  const changes=state.nativeInputChanges;await next();
  if(id==='download-individual-stop-next')assert(state.stopTriggered&&state.nativeInputChanges===changes+1,'Stop did not interrupt the pending Next');
  else assert(state.nativeInputChanges===changes,'Failed Next clicked the unavailable checkbox');
  assert(!queueAt(2,ids.length),'Stopped/failed Next advanced the queue');
  assert(ui('download-next').disabled&&ui('download-queue').hidden,'Stopped/failed Next left an actionable queue');
  assert(ui('download-apply').disabled===(id==='download-individual-error-next'),'Stop/error did not preserve the expected rescan requirement');
  assert(selectedReview().length===4,'Stopped/failed Next lost pending reviews');
  const stopped=state.nativeInputChanges;await pause(300);assert(state.nativeInputChanges===stopped,'Stopped/failed Next performed a late checkbox action');
 }else{
  if(id==='download-individual-item-change')reviewChecks()[3].click();
  else if(id==='download-individual-day-change')ui('download-results').querySelector('input[data-day="2026-11-12"]').click();
  else if(id==='download-individual-clear-all'){
   ui('download-clear').click();assert(selectedReview().length===0,'Clear did not remove review choices');await assertInvalidNext();
   ui('download-all').click();assert(selectedReview().length===4,'All did not restore review choices');
  }else if(id==='download-individual-all-change')ui('download-all').click();
  else if(id==='download-individual-mode-change')setFormat('combined');
  else if(id==='download-individual-range-change'){ui('download-start').value='2026-11-13';ui('download-start').dispatchEvent(new Event('change',{bubbles:true}))}
  else if(id==='download-individual-search-change')document.getElementById('history-search').value='changed while queue idle';
  else if(id==='download-individual-filter-change'){
   setFilter('draft');await pause(650);await next();assertNativeIds([ids[1]]);assertQueueAt(2,ids.length);return;
  }
  else if(id==='download-individual-page-size-change'){pageSelect.value='20';pageSelect.dispatchEvent(new Event('change',{bubbles:true}));await until(()=>!state.sizePending)}
  else if(id==='download-individual-native-change')nativeCheckbox('newer').click();
  else if(id==='download-individual-native-clear')document.querySelector('#native-selection button[aria-label="Clear selection"]').click();
  else throw Error('Unknown individual test: '+id);
  const selected=[...state.selected];await assertInvalidNext();assertNativeIds(selected);
  if(id==='download-individual-mode-change'){
   await apply();assertNativeIds(rangeIds);assert(ui('download-next').disabled,'Combined Apply left an individual queue active');
  }
 }
}
(async()=>{
 const script=document.createElement('script');script.src='/script.js';
 await new Promise((resolve,reject)=>{script.onload=resolve;script.onerror=()=>reject(Error('Cannot load userscript'));document.head.append(script)});
 await until(()=>ui('download-section'),5000);
 assert(ui('download-apply'),'Apply-to-website control is missing');assertRemovedControls();
 assert(ui('download-format')?.tagName==='SELECT','Download format selector is missing');
 assert(Array.from(ui('download-format').options).map(option=>option.value).sort().join(',')==='combined,individual','Unexpected download format choices');
 assert(ui('download-next')&&ui('download-queue'),'Individual queue controls are missing');
 if(id==='download-format-persistence'){
  const expected=restore==='individual'?'individual':'combined';assert(ui('download-format').value===expected,'Reload did not restore '+expected+' format');
  if(restore!=='combined'){
   const value=restore?'combined':'individual';setFormat(value);assert(localStorage.getItem(formatKey)===value,'Format was not persisted');
   location.replace('/case?id='+id+'&restore='+value);return;
  }
 }else if(id==='download-format-default'){
  assert(ui('download-format').value==='combined','Invalid stored format did not fall back to combined');
 }else setFormat(id.startsWith('download-individual-')?'individual':'combined');
 if(id==='download-format-persistence'||id==='download-format-default'){
  assert(state.nativeInputChanges===0&&state.nativeClears===0,'Format controls changed native selection');
 }else if(id==='panel-sections'){
  const submission=ui('submission-section'),download=ui('download-section');
  assert(submission&&download,'Submission and download sections must both exist');
  assert(!submission.closest('details')&&!download.closest('details'),'Main sections must not be collapsible');
  assert(Boolean(submission.compareDocumentPosition(download)&Node.DOCUMENT_POSITION_FOLLOWING),'Submission must be above download');
  for(const name of ['status-text','quota','v20-count','v20-btn','footer-msg'])assert(submission.contains(ui(name)),'Submission section lost '+name);
  for(const name of ['download-ready-text','download-start','download-end','download-format','download-scan','download-apply'])assert(download.contains(ui(name))&&ui(name).getClientRects().length,'Download control is hidden or outside its section: '+name);
  await scan();
  const groups=Array.from(download.querySelectorAll('details.af3-day-group'));
  assert(groups.length===2&&groups.every(group=>!group.open&&group.firstElementChild.tagName==='SUMMARY'),'Date groups must start collapsed with visible summaries');
  assert(groups.every(group=>group.firstElementChild.getClientRects().length),'Date headings must stay visible when collapsed');
  assert(reviewChecks().length===4&&reviewChecks().every(node=>!node.checkVisibility()),'Only job rows should be hidden by date folding');
 }else if(id==='download-date-folding'){
  await scan();
  const groups=()=>Array.from(ui('download-results').querySelectorAll('details.af3-day-group'));
  const summary=group=>group.firstElementChild;
  const master=group=>group.querySelector('input[data-day]');
  const checks=group=>Array.from(group.querySelectorAll('input[data-job-key]'));
  let [latest,earliest]=groups();
  assert(latest&&earliest&&groups().length===2,'Expected one disclosure for each date');
  assert(master(latest).dataset.day==='2026-11-13'&&master(earliest).dataset.day==='2026-11-12','Dates lost newest-first order');
  assert(groups().every(group=>!group.open&&summary(group).tagName==='SUMMARY'),'Each date should start collapsed');
  assert(groups().every(group=>master(group).getClientRects().length&&master(group).getAttribute('aria-label').includes(master(group).dataset.day)),'Collapsed day selections must stay visible and labelled');
  assert(selectedReview().length===4&&reviewChecks().every(node=>!node.checkVisibility()),'Folding changed initial selection or exposed job rows');
  summary(latest).focus();assert(root().activeElement===summary(latest),'Date toggle is not keyboard focusable');
  assert(getComputedStyle(summary(latest)).display==='list-item'&&summary(latest).getBoundingClientRect().height>=32,'Native disclosure marker or usable target is missing');
  summary(latest).click();
  assert(latest.open&&!earliest.open&&checks(latest).every(node=>node.checkVisibility()),'Opening a date did not reveal only its jobs');
  master(latest).click();
  assert(latest.open&&selectedReview().length===2&&!master(latest).checked,'Day checkbox toggled disclosure or failed to deselect its jobs');
  checks(latest)[0].click();
  assert(master(latest).indeterminate&&selectedReview().length===3,'Individual selection lost partial-day state');
  summary(latest).click();
  assert(!latest.open&&master(latest).indeterminate&&selectedReview().length===3,'Collapsing changed partial-day selection');
  master(latest).click();
  assert(!latest.open&&selectedReview().length===4&&master(latest).checked&&!master(latest).indeterminate,'Collapsed day checkbox failed or opened the date');
  ui('download-clear').click();assert(selectedReview().length===0&&groups().every(group=>!group.open),'Clear changed disclosure state');
  ui('download-all').click();assert(selectedReview().length===4,'Select all ignored collapsed jobs');
  summary(latest).click();
  ui('language-select').value='en';ui('language-select').dispatchEvent(new Event('change'));
  [latest,earliest]=groups();
  assert(latest.open&&!earliest.open&&summary(latest).textContent.includes('2 jobs'),'Language redraw lost date expansion or labels');
  assert(selectedReview().length===4,'Language redraw lost selected jobs');
  summary(latest).click();
  assert(state.confirms===0&&state.nativeCheckboxClicks===0&&state.nativeClears===0,'Folding or review selection changed the website');
  await apply();assertNativeIds(rangeIds);
  assert(groups().every(group=>!group.open),'Applying selected jobs changed expansion');
  setFormat('individual');await apply();assertNativeIds([rangeIds[0]]);
  const before=queueText(),confirms=state.confirms;
  summary(latest).click();summary(earliest).click();summary(latest).click();
  assert(queueText()===before&&!ui('download-next').disabled&&state.confirms===confirms,'Folding invalidated or advanced the individual queue');
  await next();assertNativeIds([rangeIds[1]]);
  await scan();
  assert(groups().every(group=>!group.open)&&selectedReview().length===4,'A new scan did not reset date disclosures');
 }else if(id==='history-status-filters'){
  const filters=Array.from(document.querySelectorAll('#filters button'));
  const standby='😴 待机中';
  for(let mask=0;mask<32;mask++){
   filters.forEach((node,index)=>node.setAttribute('aria-selected',String(Boolean(mask&(1<<index)))));
   await pause(550);
   const expected=mask===2?'🟢 就绪: 提交草稿':mask===4?'🔵 就绪: 失败任务重跑':standby;
   assert(ui('status-text').textContent===expected,'Wrong top status for filters '+mask+': '+ui('status-text').textContent);
   assert(!ui('v20-btn').disabled&&!ui('retry-btn').disabled,'Wrong submit availability for filters '+mask);
   assert(/就绪/.test(ui('download-ready-text').textContent)===(mask===1),'Wrong download readiness for filters '+mask+': '+ui('download-ready-text').textContent);
  }
  document.getElementById('filters').prepend(document.getElementById('failed-filter').parentElement);
  setFilter('failed');document.getElementById('draft-filter').setAttribute('aria-selected','true');await pause(550);
  assert(ui('status-text').textContent===standby&&!ui('v20-btn').disabled,'Reordered mixed filters changed standby controls');
  const unrelated=document.createElement('button');unrelated.setAttribute('aria-selected','true');unrelated.textContent='Saved draft';document.body.prepend(unrelated);
  setFilter('completed');await pause(550);
  assert(ui('status-text').textContent===standby&&!ui('v20-btn').disabled&&/就绪/.test(ui('download-ready-text').textContent),'Unrelated selection changed the independent section states');
 }else if(id==='history-status-click'){
  const group=document.getElementById('filters');
  const selected=()=>Array.from(group.querySelectorAll('[aria-selected="true"]'),n=>n.id).sort().join();
  for(const [name,mode] of [['v20-btn','draft'],['retry-btn','failed']]){
   setFilter('completed');document.getElementById('examples-filter').setAttribute('aria-selected','true');
   const prompts=[];window.confirm=message=>{prompts.push({message,selected:selected()});return false};
   ui(name).click();ui(name).click();
   await until(()=>prompts.length===1&&!ui(name).disabled,4500);
   assert(prompts[0].selected===mode+'-filter'&&(mode==='draft'?/草稿/:/失败/).test(prompts[0].message),'Confirmation used the wrong job list');
   assert(!state.rowOpens&&!state.menus.length,'Cancelled start opened a job');
   window.confirm=()=>{state.confirms++;setFilter('completed');return true};
   ui(name).click();await pause(200);
   assert(!state.rowOpens&&!state.menus.length&&selected()==='completed-filter'&&ui('stop-btn').disabled,'Filter change during confirmation started a batch');
  }
  assert(state.confirms===2,'Missing or extra pre-run confirmation');state.confirms=0;
 }else if(id==='history-status-delay'||id==='history-status-stop'){
  const draft=document.getElementById('draft-filter');let clicks=0;
  draft.onclick=()=>{
   clicks++;setFilter('draft');const spinner=document.createElement('mat-spinner');spinner.textContent='Loading';draft.closest('gdm-af-history').append(spinner);
   setTimeout(()=>{document.getElementById('rows').lastElementChild.remove();spinner.remove()},450);
  };
  const prompts=[];window.confirm=message=>{prompts.push(message);return false};
  ui('v20-btn').click();await until(()=>clicks===1,2000);
  assert(ui('fasta-generate').disabled&&ui('download-scan').disabled&&ui('retry-btn').disabled&&ui('account-login').disabled,'Filter change was not exclusive');
  if(id==='history-status-stop')ui('stop-btn').click();
  await until(()=>!ui('v20-btn').disabled,4000);await pause(550);
  assert(clicks===1&&!state.rowOpens&&!state.menus.length&&prompts.length===(id==='history-status-stop'?0:1),'Stopped or pending filter change opened a task');
  if(prompts.length)assert(/当前页识别任务行：1\b/.test(prompts[0]),'Confirmation used stale rows: '+prompts[0]);
 }else if(id==='download-account-change'||id==='download-account-queue'){
  if(id==='download-account-queue')setFormat('individual');
  await scan();assert(reviewChecks().length===4,'Account fixture did not scan expected jobs');
  if(id==='download-account-queue'){await apply();assertQueueAt(1,4)}
  const changes=state.nativeInputChanges,clears=state.nativeClears;
  window.WIZ_global_data.oPEP7c='second@example.com';
  if(id==='download-account-change')await apply();
  await pause(600);
  assert(ui('download-apply').disabled&&ui('download-next').disabled,'Account switch retained an actionable scan or queue');
  assert(reviewChecks().length===0,'Previous account results remained after switching');
  ui('download-apply').disabled=false;await apply();
  if(id==='download-account-queue')await assertInvalidNext();
  assert(state.nativeInputChanges===changes&&state.nativeClears===clears,'Account change applied previous account selection');
 }else if(id==='download-page-size-last-page'){
  assert(document.getElementById('page-range').textContent==='226 – 250 of 250','Fixture did not start on the last25-row page');
  await scan();
  assert(reviewChecks().length===250&&!ui('download-apply').disabled,'Delayed last-page reflow lost matching rows: '+reviewChecks().length);
  assert(!state.earlySizeNavigation&&state.page===0&&state.sizeChanges.join(',')==='100','Scan started pagination before the100-row refresh');
 }else if(sizeScan){
  const before=[...state.selected],fails=['download-page-size-native-missing','download-page-size-context','download-page-size-user-change'].includes(id);
  await scan();
  if(fails){
   assert(!reviewChecks().length&&ui('download-apply').disabled,'Failed100-row preparation published an actionable scan');assertReviewUnavailable();
   assert(/100|筛选|搜索|每页|changed/i.test(ui('download-status').textContent),'Preparation failure was not explained: '+ui('download-status').textContent);
   if(id==='download-page-size-native-missing')assert(sizeValue()==='25'&&state.sizeChanges.length===0,'Missing100 option changed page size');
   else assert(state.sizeChanges.join(',')===(id==='download-page-size-context'?'100':'100,20'),'Preparation overrode the user context/size change');
   ui('download-apply').disabled=false;await apply();assertNativeIds(before);
   assert(state.changes===0&&state.nativeInputChanges===0&&state.nativeClears===0,'Failed preparation paginated or changed native selection');
  }else{
   assert(reviewChecks().length===4&&state.pages.length===3&&new Set(state.navigation).size===3&&state.page===0,'100-row scan lost real pagination/date matches');
   const changes=id==='download-page-size-already'?0:1;
   assert(state.sizeChanges.length===changes,'Page size was not chosen exactly once');
   await apply();assertNativeIds(rangeIds);
   await scan();assert(reviewChecks().length===4&&state.sizeChanges.length===changes,'Rescan clicked an already100 page-size control');
   const logText=document.getElementById('af3-dev-panel').shadowRoot.getElementById('af3-log-body')?.textContent||'';
   assert(/开始查找任务：2026-11-12 至 2026-11-13；筛选 completed。/.test(logText),'Detailed find-jobs start log missing: '+logText.slice(-400));
   assert(/查找完成：匹配 4 个；日期无法识别 0 个。/.test(logText),'Detailed find-jobs result log missing: '+logText.slice(-400));
   if(id.startsWith('download-page-size-material'))assert(state.selectOpens===1&&state.sizeOptionClicks===1&&!state.foreignOptionClicks&&!document.getElementById('download-size-panel')&&document.getElementById('foreign-size-panel'),'Material selection used an unrelated100 option or leaked its panel');
  }
 }else if(applyRange){
  await scan();assert(reviewChecks().length===4,'Apply range fixture lost its date matches');
  assert(state.nativeCheckboxClicks===0&&state.nativeClears===0,'Finding jobs changed pre-existing selection');
  const targets=id==='download-menu-apply-subset'?['start-late']:rangeIds;
  if(id==='download-menu-apply-subset'){
   ui('download-clear').click();reviewChecks().find(input=>input.dataset.jobKey==='id:start-late').click();
  }
  if(id==='download-menu-apply-identity-change')jobs.find(job=>job.id==='end-late').publicId='changed-after-scan';
  const menus=state.menus.length,pages=state.visited.length;
  await apply();
  if(id==='download-menu-apply-identity-change'){
   assert(!state.selected.has('end-late')&&ui('download-apply').disabled,'A replacement identity was selected or the incomplete result stayed actionable');
  }else if(id==='download-menu-apply-no-count'){
   assert(state.nativeInputChanges===0&&state.nativeClears===0&&ui('download-apply').disabled,'An unreadable native selection count allowed unchecked application');
   assertNativeIds(['older','hidden-old-selection']);
  }else if(id==='download-menu-apply-extra-selection'){
   assert(state.stopTriggered&&state.selected.has('old-tail-0'),'Unexpected outside selection was not injected');
   assert(ui('download-apply').disabled&&ui('download-queue').hidden,'Outside native selection passed exact verification');
  }else{
   const individual=id==='download-individual-menu-apply-range';
   assertNativeIds(individual?[targets[0]]:targets);
   assert(!ui('download-apply').disabled&&state.nativeClears===1,'Range apply failed or left hidden old selections');
   if(individual){assertQueueAt(1,4);await next();assertNativeIds([targets[1]]);assertQueueAt(2,4)}
   const appliedMenus=state.menus.slice(menus),appliedPages=state.visited.slice(pages);
   assert(appliedMenus.every(jobId=>rangeIds.includes(jobId)),'Apply read identities outside the reviewed range: '+appliedMenus);
   if(id==='download-menu-apply-ascending')assert(appliedPages.includes(4),'Ascending history did not reach targets on the last page');
   else assert(appliedPages.every(index=>index<=2),'Apply scanned old history after all targets were verified: '+appliedPages);
  }
 }else if(id.startsWith('download-individual-')){
  await checkIndividual();
 }else if(dateScan){
  state.selected.add('older');state.selected.add('hidden-old-selection');renderNativeSelection();
  const before=[...state.selected];state.visited=[];state.navigation=[];
  const boundary=id==='download-menu-date-boundary',future=id==='download-menu-date-future';
  const start=boundary?'2026-11-08':future?'2027-01-01':'2026-11-12';
  const end=boundary?'2026-11-08':future?'2027-01-02':'2026-11-13';
  await scan(start,end);
  assertNativeIds(before);
  assert(state.nativeCheckboxClicks===0&&state.nativeInputChanges===0&&state.nativeClears===0,'Date scan changed the website selection');
  if(id==='download-menu-date-sort-change'){
   assert(reviewChecks().length===0&&ui('download-apply').disabled,'Changed sort published an incomplete scan');assertReviewUnavailable();
  }else{
   const expected=jobs.filter(job=>/^\d{4}-\d{2}-\d{2}/.test(job.modified)&&job.modified.slice(0,10)>=start&&job.modified.slice(0,10)<=end).map(job=>job.id);
   assert(reviewChecks().length===expected.length,'Date fast path lost matches: '+ui('download-status').textContent);
   assert(reviewChecks().every(input=>expected.includes(input.dataset.jobKey.slice(3))),'Date fast path chose an outside job');
   assert(state.menus.length===expected.length&&state.menus.every(jobId=>expected.includes(jobId)),'Scan resolved IDs outside its date range');
   const fallback=['download-menu-date-ascending','download-menu-date-name','download-menu-date-search','download-menu-date-generic','download-menu-date-unknown','download-menu-date-disorder'].includes(id);
   const pages=fallback?state.pages.length:future?1:2;
   assert(pageSize===100&&sizeValue()==='100','Date scan did not keep100 rows per page');
   assert(new Set([0,...state.navigation]).size===pages,'Wrong scanned page count: '+state.navigation+' expected '+pages);
   assert(state.page===0,'Date scan did not return to the first page');
   if(id==='download-menu-date-unknown')assert(/1\s*个/.test(ui('download-status').textContent),'Unreadable date was not counted');
   if(future)assertReviewUnavailable();
  }
 }else if(id==='download-invalid-range'){
  await scan('2026-11-14','2026-11-12');assert(state.changes===0&&ui('download-apply').disabled,'Reversed range was actionable');assertReviewUnavailable();
  await scan('','2026-11-13');assert(state.changes===0&&ui('download-apply').disabled,'Empty range was actionable');assertReviewUnavailable();
 }else if(id==='download-zero'||id==='download-empty-history'||id==='download-empty-loading-history'){
  await scan('2020-01-01','2020-01-01');assert(reviewChecks().length===0&&ui('download-apply').disabled,'Zero matches allowed application');assertReviewUnavailable();
  assert(/匹配 0 个/.test(ui('download-status').textContent),'Empty history did not finish a zero-match scan: '+ui('download-status').textContent);
 }else if([...invalidLinkCases,...failedMenuCases,'download-duplicate','download-stable-collision','download-stale-page','download-repeating-page','download-stop-scan','download-context-change'].includes(id)){
  const selected=[...state.selected];
  await scan();assert(ui('download-apply').disabled,'Incomplete/ambiguous/unsupported scan allowed application');assertReviewUnavailable();
  assert(state.nativeCheckboxClicks===0&&state.nativeInputChanges===0&&state.nativeClears===0,'Failed scan modified native selection');assertNativeIds(selected);
  ui('download-apply').disabled=false;await apply();
  assert(state.nativeCheckboxClicks===0&&state.nativeInputChanges===0&&state.nativeClears===0,'Forced Apply bypassed a failed scan');assertNativeIds(selected);
 }else if(['download-noncompleted','download-examples-filter','download-multi-filter','download-ambiguous-filter'].includes(id)){
  const group=document.getElementById('filters'),clicks=[];
  group.addEventListener('click',e=>clicks.push(e.target.id));
  if(id==='download-multi-filter'){
   for(const button of group.querySelectorAll('button')){
    button.setAttribute('aria-selected',String(button.id!=='completed-filter'));
    button.onclick=()=>button.setAttribute('aria-selected',String(button.getAttribute('aria-selected')!=='true'));
   }
  }
  if(id==='download-ambiguous-filter'){setFilter('draft');group.append(group.firstElementChild.cloneNode(true))}
  await scan();
  if(id==='download-ambiguous-filter')assert(!clicks.length&&!reviewChecks().length&&ui('download-apply').disabled,'Ambiguous status was clicked');
  else{
   assert(group.querySelectorAll('[aria-selected="true"]').length===1&&group.querySelector('[aria-selected="true"]').id==='completed-filter'&&selectedReview().length===4,'Find jobs did not isolate Completed: '+ui('download-status').textContent);
   assert(clicks.length===new Set(clicks).size,'Status chip repeatedly clicked');
  }
  assert(!state.nativeCheckboxClicks&&!state.nativeClears&&!state.confirms,'Filter switching changed website selections');
 }else if(id==='download-ready-states'){
  await until(()=>/就绪|ready/i.test(ui('download-ready-text').textContent));
  setFilter('draft');await until(()=>/待命|待机|等待|waiting|standby/i.test(ui('download-ready-text').textContent));
  setFilter('completed');await scan();
  assert(state.readiness.some(text=>/运行|进行|正在|running|loading|scanning|applying/i.test(text)),'Scan omitted running state');
  await apply();await until(()=>/就绪|ready|官网|website/i.test(ui('download-ready-text').textContent));
  assert(ui('status-text').textContent==='😴 待机中'&&submissionStatuses.every(text=>text==='😴 待机中'),'Download activity replaced the submission status');
 }else{
  const single=id==='download-single-day';await scan(single?'2026-11-13':'2026-11-12','2026-11-13');
  const expected=id==='download-over-fifty'?51:single?2:['download-unknown-date','download-calendar-invalid','download-clock-invalid'].includes(id)?3:4;
  assert(reviewChecks().length===expected,'Wrong date range count: '+reviewChecks().length+' expected '+expected+'; '+ui('download-status').textContent);
  assert(new Set(reviewChecks().map(input=>input.dataset.jobKey)).size===expected,'Distinct review tasks share an identity');
  assertNoScriptDownload();assert(state.nativeCheckboxClicks===0&&state.nativeClears===0,'Scanning changed native selection');
  assert(pageSize===100&&state.pages.length===3&&new Set([0,...state.navigation]).size===3,'Scan omitted a native100-row page');
  if(id==='download-reset-first')assert(state.navigation[0]===0&&state.page===0,'Scan did not reset the native100-row paginator to First');
  if(['download-unknown-date','download-calendar-invalid','download-clock-invalid'].includes(id))assert(/无法|识别|未知|unknown|unreadable|invalid/i.test(ui('download-status').textContent),'Unrecognized date was not reported');
  if(id==='download-busy'){
   assert(state.confirms===0,'Submission bypassed exclusion during scan');
   assert(!ui('account-login').disabled&&ui('account-login').getAttribute('aria-disabled')==='false','Switch stayed disabled after scanning');
   await apply();
   assert(!ui('account-login').disabled&&ui('account-login').getAttribute('aria-disabled')==='false','Switch stayed disabled after application');
  }else if(id==='download-select'){
   ui('download-clear').click();assert(selectedReview().length===0&&ui('download-apply').disabled,'Clear selection stayed actionable');
   ui('download-all').click();assert(selectedReview().length===4,'Select all lost matches');
   reviewChecks()[0].click();await apply();assert(state.selected.size===3,'Individual deselection was ignored');
  }else if(id==='download-apply-fallback-twin'){
   ui('download-clear').click();reviewChecks().find(input=>input.dataset.jobKey==='row:'+JSON.stringify([jobs[1].name,jobs[1].modified])).click();
   const twin={...jobs[1],id:'new-unreviewed-twin'};jobs.push(twin);visibleJobs.push(...fillers(100-visibleJobs.length%100),twin);reflowPages();
   await apply();
   assert(ui('download-apply').disabled&&state.visited.includes(3),'A newly ambiguous fallback identity escaped full-history verification');
   assertNativeIds(['end-late']);
  }else if(id==='download-day-selection'){
   ui('download-results').querySelector('input[data-day="2026-11-13"]').click();assert(selectedReview().length===2,'Day deselection failed');
   await apply();assertNativeIds(['start-late','start-early']);
  }else if(id==='download-changed-range'){
   ui('download-start').value='2026-11-13';ui('download-start').dispatchEvent(new Event('change',{bubbles:true}));
   await apply();assert(state.nativeCheckboxClicks===0&&state.confirms===0&&reviewChecks().length===0&&ui('download-apply').disabled,'Changed date range reused prior results');
  }else if(id==='download-changed-filter'){
   setFilter('draft');await apply();assertNativeIds(rangeIds);
   assert(state.confirms===1&&document.getElementById('completed-filter').getAttribute('aria-selected')==='true','Apply failed to restore the reviewed filter');
  }else if(id==='download-changed-search'||id==='download-changed-page-size'){
   if(id==='download-changed-search')document.getElementById('history-search').value='changed after scan';
   else{pageSelect.value='20';pageSelect.dispatchEvent(new Event('change',{bubbles:true}));await until(()=>!state.sizePending)}
   await apply();assert(state.nativeCheckboxClicks===0&&state.nativeClears===0&&state.confirms===0,'Changed context applied old results');
   assert(selectedReview().length===4,'Changed context lost review choices');
   if(id==='download-changed-page-size')assert(pageSize===20&&state.sizeChanges.join(',')==='100,20','Apply restored100 after a user page-size change');
  }else if(id==='download-changed-metadata'||id==='download-changed-fallback'){
   ui('download-clear').click();const key=id==='download-changed-metadata'?'id:end-late':'row:'+JSON.stringify([jobs[1].name,jobs[1].modified]);
   const selected=reviewChecks().find(element=>element.dataset.jobKey===key);assert(selected,'Target review row is missing');selected.click();
   jobs[1].modified='2026-11-13 22:59';renderRows();await apply();
   assert(state.nativeCheckboxClicks===0&&selectedReview().length===1,'Changed identity was applied or lost pending choice');
  }else if(id==='download-cancel-apply'){
   await apply();assert(state.confirms===1&&state.nativeCheckboxClicks===0&&state.nativeClears===0,'Cancel did not preserve native selection');
   assertNativeIds(['older','hidden-old-selection']);assert(selectedReview().length===4,'Cancel lost review choices');
  }else if(id==='download-confirm-context-change'){
   await apply();assert(state.confirms===1&&state.nativeClears===0&&state.nativeInputChanges===0&&state.nativeCheckboxClicks===0,'Context change during confirmation modified native selection');
   assertNativeIds(['older','hidden-old-selection']);assert(selectedReview().length===4,'Confirmation context change lost review choices');
  }else if(id==='download-clear-failure'){
   await apply();assert(state.nativeClears===1&&state.nativeCheckboxClicks===0&&selectedReview().length===4,'Failed native clear did not abort safely');
  }else if(id==='download-menu-replaced-before-click'||id==='download-menu-replaced-after-click'){
   await apply();assert(state.stopTriggered,'Row identity replacement was not exercised');
   assert(state.nativeInputChanges===(id==='download-menu-replaced-after-click'?1:0),'A replacement row was clicked or counted from a detached checkbox');
   assert(ui('download-apply').disabled&&selectedReview().length===4,'Row replacement retained an actionable scan or lost reviews');
   const changes=state.nativeInputChanges;await pause(200);assert(state.nativeInputChanges===changes,'Row replacement allowed late checkbox actions');
  }else if(id==='download-partial-error'){
   await apply();assertNativeIds(['end-late']);assert(selectedReview().length===4,'Partial apply lost review choices');
  }else if(['download-stop-apply','download-stop-restart','download-apply-native-change','download-apply-context-change','download-apply-metadata-change','download-apply-offpage-metadata-change'].includes(id)){
   await apply();assert(state.stopTriggered,'Interruption was not exercised');
   const offpage=id==='download-apply-offpage-metadata-change';
   assert(state.nativeInputChanges===(offpage?3:id==='download-apply-native-change'?2:1),'Application continued after stop/change: nativeInputChanges='+state.nativeInputChanges+', selected='+[...state.selected]+', status='+ui('download-status').textContent);
   if(offpage){
    assertNativeIds(['end-late','start-late','start-early']);
    assert(/部分勾选|partial/i.test(ui('download-status').textContent),'Missing off-page target omitted partial-selection warning');
   }
   assert(selectedReview().length===4,'Interrupted application lost review choices');
   const changes=state.nativeInputChanges;await pause(300);assert(state.nativeInputChanges===changes,'Stop/change allowed a late checkbox action');
   if(id==='download-stop-restart'){await apply();assertNativeIds(rangeIds)}
  }else{
   if(id==='download-preselection'||id==='download-menu-preselection')assertNativeIds(['older','hidden-old-selection']);
   if(id==='download-late-preselection'){state.selected.add('older');renderNativeSelection()}
   await apply();
   const targetIds=single?['end-late','end-early']:id==='download-over-fifty'?jobs.map(job=>job.id):rangeIds.filter(jobId=>!(['download-unknown-date','download-calendar-invalid','download-clock-invalid'].includes(id)&&jobId==='start-late'));
   assertNativeIds(targetIds);assert(selectedReview().length===expected,'Application lost review choices');
   if(id==='download-menu-preselection')assert(state.nativeClears===1,'Menu-ID application did not globally replace the old native selection');
   if(officialLinks||menuIdentity){
    for(const jobId of ['end-early','start-late']){
     ui('download-clear').click();
     const choice=reviewChecks().find(input=>input.dataset.jobKey==='id:'+jobId);
     assert(choice,'Website job ID was not normalized: '+jobId);choice.click();
     await apply();assertNativeIds([jobId]);
    }
   }
   if(id==='download-preselection'||id==='download-late-preselection')assert(state.nativeClears===1,'Prior native selection was not globally replaced');
   if(id==='download-repeat-apply'){await apply();assertNativeIds(rangeIds);assert(state.nativeClears===1,'Repeat apply failed to reconcile existing selection')}
   if(id==='download-over-fifty'){
    assert(document.querySelector('button.download-button').disabled,'Native bulk limit above 50 was bypassed');
    assert(/50/.test(ui('download-section').textContent),'Native 50-job limit was not explained');
   }
   if(id==='download-manual-native'){
    await manualNativeDownload();assertNativeIds(rangeIds);
   }
  }
 }
 assertRemovedControls();
 assertNoScriptDownload();
 assert(menuIdentity||state.menus.length===0,'Script opened a native task menu');
 if(menuIdentity){
  const transferred=id==='download-menu-owner-changed';
  assert(closedIdentityMenus===state.menus.length-(transferred?1:0),'An identity menu was left open');
  assert(!document.querySelector('[role="menu"]:not(#user-owned-menu):not([data-user-owned])'),'Owned menu was not cleaned up');
  if(['download-menu-busy','download-menu-preopened','download-menu-takeover'].includes(id))assert(document.getElementById('user-owned-menu'),'An unrelated user menu was closed');
  if(['download-menu-busy','download-menu-preopened'].includes(id))assert(state.menus.length===0,'An existing user menu was toggled');
  if(transferred||id==='download-menu-panel-replaced')assert(document.querySelector('[role="menu"][data-user-owned]')&&!state.userMenuEvents,'A taken-over menu received scripted actions');
 }
 if(id==='download-menu-rerender'||id==='download-individual-menu-rerender')assert(state.rerenders===state.nativeInputChanges&&state.rerenders>=4,'Unchanged-ID row replacement was not exercised for every selected job');
 assert(state.transportCalls.length===0,'Independent transfer was invoked: '+state.transportCalls);
 assert(state.submits===0&&state.clones===0&&state.deletes===0&&state.rowOpens===0,'Unrelated native action: '+JSON.stringify(state));
 assert(state.errors.length===0,state.errors.join('; '));
 parent.postMessage({type:'af3-case-result',result:{passed:true,message:'native selections='+state.selected.size+', script downloads=0, manual native ZIP actions='+state.bulkDownloads.length+', independent transfers=0'}},location.origin);
})().catch(error=>parent.postMessage({type:'af3-case-result',result:{passed:false,message:error.message}},location.origin));
</script>'''


SCENARIOS = [
    'panel-sections', 'download-date-folding',
    'download-account-change', 'download-account-queue',
    'history-status-filters', 'history-status-click', 'history-status-delay', 'history-status-stop',
    'download-multi-filter', 'download-ambiguous-filter',
    'download-page-size-native', 'download-page-size-already', 'download-page-size-native-missing',
    'download-page-size-last-page',
    'download-page-size-material', 'download-page-size-material-owns', 'download-page-size-context', 'download-page-size-user-change',
    'download-range', 'download-reset-first', 'download-single-day', 'download-select', 'download-loading-rows',
    'download-day-selection', 'download-zero', 'download-invalid-range',
    'download-menu-apply-range', 'download-menu-apply-subset', 'download-menu-apply-no-count',
    'download-menu-apply-identity-change', 'download-menu-apply-extra-selection', 'download-individual-menu-apply-range',
    'download-menu-apply-ascending', 'download-apply-fallback-twin',
    'download-unknown-date', 'download-calendar-invalid', 'download-clock-invalid',
    'download-duplicate', 'download-stable-ids', 'download-stable-collision',
    'download-menu-ids', 'download-menu-cross-page', 'download-menu-delayed', 'download-menu-aria-delayed', 'download-menu-stop-before-binding', 'download-menu-preselection',
    'download-menu-date-desc', 'download-menu-date-aria', 'download-menu-date-boundary', 'download-menu-date-future',
    'download-menu-date-ascending', 'download-menu-date-name', 'download-menu-date-search', 'download-menu-date-generic',
    'download-menu-date-unknown', 'download-menu-date-disorder', 'download-menu-date-reset', 'download-menu-date-loading', 'download-menu-date-sort-change',
    'download-menu-rerender', 'download-individual-menu-rerender',
    'download-menu-replaced-before-click', 'download-menu-replaced-after-click', 'download-individual-menu', 'download-individual-menu-swap',
    'download-menu-missing', 'download-menu-conflict', 'download-menu-foreign', 'download-menu-malformed', 'download-menu-collision', 'download-menu-equivalent',
    'download-menu-stop', 'download-menu-context', 'download-menu-account', 'download-menu-row-replaced', 'download-menu-busy', 'download-menu-preopened', 'download-menu-takeover', 'download-menu-panel-replaced', 'download-menu-owner-changed',
    'download-official-links', 'download-official-links-absolute', 'download-official-links-mixed', 'download-official-links-cross-page',
    'download-official-links-foreign', 'download-official-links-non-http', 'download-official-links-malformed',
    'download-official-links-collision', 'download-official-links-ambiguous-row',
    'download-preselection', 'download-late-preselection',
    'download-noncompleted', 'download-examples-filter', 'download-stop-scan',
    'download-context-change', 'download-busy', 'download-stale-page',
    'download-repeating-page', 'download-loading-page', 'download-loading-paginator',
    'download-empty-history', 'download-empty-loading-history', 'download-changed-range', 'download-changed-filter',
    'download-changed-search', 'download-changed-page-size', 'download-changed-metadata', 'download-changed-fallback',
    'download-cancel-apply', 'download-confirm-context-change', 'download-clear-failure', 'download-partial-error',
    'download-stop-apply', 'download-stop-restart', 'download-apply-native-change',
    'download-apply-context-change', 'download-apply-metadata-change', 'download-apply-offpage-metadata-change',
    'download-repeat-apply', 'download-delayed-count', 'download-over-fifty', 'download-manual-native',
    'download-ready-states',
    'download-format-default', 'download-format-persistence',
    'download-individual-sequence', 'download-individual-official-links', 'download-individual-subset',
    'download-individual-preselection', 'download-individual-repeat-apply',
    'download-individual-item-change', 'download-individual-day-change',
    'download-individual-clear-all', 'download-individual-all-change',
    'download-individual-mode-change', 'download-individual-range-change',
    'download-individual-search-change', 'download-individual-filter-change', 'download-individual-page-size-change',
    'download-individual-native-change', 'download-individual-native-clear',
    'download-individual-native-identity-swap',
    'download-individual-stop-next', 'download-individual-error-next',
]


def main():
    harness = runpy.run_path(str(Path(__file__).with_name('test_submission.py')))
    runner = harness['main']
    runner.__globals__.update(
        CASE=CASE,
        SCENARIOS=SCENARIOS,
        PAGE=harness['PAGE'].replace('85000', "id.includes('-menu')?60000:25000").replace('85 seconds', 'the case deadline'),
    )
    os.environ['AF_TEST_CASES'] = os.environ.get('AF_DOWNLOAD_TEST_CASES', ','.join(SCENARIOS))
    runner()


if __name__ == '__main__':
    main()
