// Pure interaction harness; browser verification covers layout and real controls.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const root=new URL('../',import.meta.url);
const events={};const globals={};const storage=new Map();let html='';let exported;
const result={innerHTML:'',textContent:''};
const context={window:{},location:{hash:''},document:{addEventListener:(name,fn)=>events[name]=fn,getElementById:()=>result,createElement:()=>({click(){},remove(){}}),body:{append(){}}},
 localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},
 addEventListener:(name,fn)=>globals[name]=fn,setTimeout:()=>{},Blob,URL:{createObjectURL:b=>{exported=b;return 'blob:fixture';},revokeObjectURL(){}},
 FormData:class{constructor(form){this.values=form.values;}get(k){return this.values[k]||'';}}};
for(const file of ['data.js','library.js'])runInNewContext(readFileSync(new URL(file,root),'utf8'),context);
const library=context.window.M365Library;
const render=()=>html=library.render();
library.mount({render,home:render,toast(){},openModule(){}});
render();assert.match(html,/17 results/);assert.equal((html.match(/Open scenario/g)||[]).length,17);
for(const area of context.window.M365_DATA.catalog)assert.ok(html.includes(area.name.replace(/&/g,'&amp;')),area.name);
assert.match(html,/Live|live-tenant testing is pending/);
const change=(field,value)=>events.change({target:{dataset:{libraryFilter:field},value}});
change('type','Executable pack');assert.equal((html.match(/Open scenario/g)||[]).length,1);
change('type','All');
events.submit({preventDefault(){},target:{id:'library-search',querySelector:()=>({value:'noncompliant'})}});
assert.match(html,/Device marked noncompliant/);assert.equal((html.match(/Open scenario/g)||[]).length,1);
events.submit({preventDefault(){},target:{id:'library-search',querySelector:()=>({value:''})}});
function click(selector,dataset){events.click({target:{closest:s=>s===selector?{dataset}:null}});}
click('[data-library-action]',{libraryAction:'planned'});assert.match(html,/5 results/);assert.equal((html.match(/View coverage/g)||[]).length,5);
context.location.hash='#scenario/mail-ndr';globals.hashchange();assert.match(html,/Outcome and prerequisites/);
click('[data-library-tab]',{libraryTab:'automation'});assert.match(html,/mail-flow-pack.zip/);assert.match(html,/Live tenant verification pending/);
click('[data-library-tab]',{libraryTab:'runbook'});assert.match(html,/guided\/index.html#exchange-hybrid-relay-denied/);
events.input({target:{id:'scenario-notes',value:'Synthetic evidence: scope still unknown.'}});
events.change({target:{dataset:{libraryStep:'0'},checked:true}});
click('[data-library-action]',{libraryAction:'save-case'});assert.ok(storage.has('m365-synthetic-case-mail-ndr'));
click('[data-library-action]',{libraryAction:'export-case'});const text=await exported.text();assert.match(text,/scope still unknown/);assert.match(text,/no diagnosis or resolution is verified/);
context.location.hash='#scenario/signin-block';globals.hashchange();click('[data-library-tab]',{libraryTab:'runbook'});assert.match(html,/guided\/index.html#entra-conditional-access-block/);
context.location.hash='#scenario/not-real';globals.hashchange();assert.match(html,/Scenario not found/);
context.location.hash='#scenario/%invalid';globals.hashchange();assert.match(html,/Invalid scenario link/);
events.submit({preventDefault(){},target:{id:'pack-builder',values:{mode:'Fixture',auth:'ExistingSession'}}});assert.match(result.innerHTML,/Download launcher/);assert.match(result.innerHTML,/-Mode &#39;Fixture&#39;/);
events.submit({preventDefault(){},target:{id:'pack-builder',values:{mode:'Live',auth:'ExistingSession'}}});assert.match(result.textContent,/requires a tenant GUID/);
console.log('Scenario library checks passed: all workloads, filtering, readiness, routing, runbook persistence/export, launcher and invalid links.');
