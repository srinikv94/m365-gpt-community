/* Community guided incident engine. Static only. No backend calls, tenant access or automatic execution. */
(() => {
  'use strict';
  const cases = Array.isArray(window.M365_GUIDED_CASES) ? window.M365_GUIDED_CASES : [];
  const $ = id => document.getElementById(id);
  const h = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const priority = { 'Exchange & Hybrid': 0, 'Entra ID & Security': 1 };
  cases.sort((a,b) => (priority[a.track] ?? 2) - (priority[b.track] ?? 2));
  let initial=cases[0]||null;
  try { initial=cases.find(c=>c.id===decodeURIComponent(window.location?.hash?.slice(1)||''))||initial; } catch {}
  const state = {selected: initial, nodeId: initial?.startNode, path: [], notes: ''};
  const list = items => `<ul>${items.map(x=>`<li>${h(x)}</li>`).join('')}</ul>`;

  function renderList() {
    $('case-count').textContent = `${cases.length} cases`;
    $('case-list').innerHTML = cases.map(c => `<button type="button" role="listitem" class="case-choice ${state.selected?.id===c.id?'active':''}" data-case="${h(c.id)}" aria-pressed="${state.selected?.id===c.id}"><span class="case-track">${h(c.track)}</span><strong>${h(c.title)}</strong><small>${h(c.level)} · ${h(c.summary)}</small></button>`).join('');
  }

  function renderIntro() {
    const c = state.selected;
    if (!c) { $('case-intro').innerHTML='<h2>No validated incident scenarios are available yet.</h2>';return; }
    const sources = c.sourceDocs.map((url,i) => `<a target="_blank" rel="noopener noreferrer" href="${h(url)}">Microsoft Learn source ${i+1} ↗</a>`).join('');
    $('case-intro').innerHTML = `<div class="guided-intro"><div class="guided-meta"><span class="guided-pill checked">Reviewed ${h(c.reviewedOn)}</span><span class="guided-pill">${h(c.track)}</span><span class="guided-pill">${h(c.level)}</span></div><h2 id="current-title">${h(c.title)}</h2><p>${h(c.summary)}</p><div class="guided-links">${sources}</div></div>`;
  }

  function trail() {
    if (!state.path.length){$('case-trail').innerHTML='';return;}
    const steps=state.path.map(s => {
      const n=state.selected.nodes[s.nodeId];const o=n.options[s.optionIndex];
      return `<li><strong>${h(n.title)}</strong> → ${h(o.label)} <span class="trail-reason">(${h(o.reason)})</span></li>`;
    });
    $('case-trail').innerHTML=`<div class="guided-trail"><h3>Evidence and decisions recorded</h3><ol>${steps.join('')}</ol></div>`;
  }

  function renderWorkspace() {
    const c = state.selected;
    if (!c) { $('case-step').innerHTML='';return; }
    const node = c.nodes[state.nodeId];
    const width = node.type==='outcome' ? 100 : Math.min(90, Math.max(8,(state.path.length+1)*20));
    const progress=`<div class="guided-progress"><strong>Investigation</strong><div class="bar" aria-hidden="true"><div class="fill" style="width:${width}%"></div></div><span>${state.path.length} decisions${node.type==='outcome'?' · outcome reached':''}</span></div>`;
    let body='';
    if (node.type === 'question') {
      body=`<div class="eyebrow">EVIDENCE CHECK · STEP ${state.path.length+1}</div><h3>${h(node.title)}</h3><p class="prompt">${h(node.prompt)}</p><div class="safe-check"><strong>Read-only diagnostic:</strong> ${h(node.safeCheck)}</div><div class="eyebrow">CHOOSE THE FINDING THAT MATCHES YOUR EVIDENCE</div><div class="choice-options">${node.options.map((o,i)=>`<button type="button" class="choice-option" data-option="${i}"><span>${h(o.label)}<small>${h(o.reason)}</small></span><span class="arrow" aria-hidden="true">→</span></button>`).join('')}</div>`;
    } else {
      body=`<div class="eyebrow">INVESTIGATION OUTCOME · NOT A CONFIRMED DIAGNOSIS</div><div class="guided-outcome"><h3>${h(node.title)}</h3><p>${h(node.explanation)}</p></div><div class="outcome-grid"><div class="outcome-card"><h4>Evidence to preserve / obtain</h4>${list(node.evidenceNeeded)}</div><div class="outcome-card"><h4>Safe next steps</h4>${list(node.nextSteps)}</div><div class="outcome-card"><h4>How to validate</h4>${list(node.validation)}</div><div class="outcome-card"><h4>Escalation path</h4><p>${h(node.escalation)}</p></div></div>`;
    }
    const actions=`<div class="guided-actions"><button type="button" class="gbtn" data-action="back" ${state.path.length?'':'disabled'}>← Previous decision</button><button type="button" class="gbtn" data-action="restart">Restart case</button>${node.type==='outcome'?'<button type="button" class="gbtn primary" data-action="export">↓ Export incident notes (.md)</button>':''}</div>`;
    $('case-step').innerHTML=progress+body+actions+`<div class="guided-notes"><h3>Investigation notes (optional)</h3><p>Use only hypothetical or sanitized details. Notes stay in this browser tab until you export them; never enter production credentials or personal data.</p><label for="incident-notes" class="eyebrow">YOUR NOTES</label><textarea id="incident-notes" class="field" maxlength="4000" placeholder="Example: Synthetic NDR from 2026-10-01 09:00 UTC; external smart host returned 554...">${h(state.notes)}</textarea><div class="guided-actions"><button class="gbtn" type="button" data-action="export">↓ Export current investigation</button></div></div>`;
    trail();
  }

  function render() {renderList();renderIntro();renderWorkspace();}

  function choose(index) {
    const node=state.selected?.nodes[state.nodeId];
    if (!node||node.type!=='question'||!Number.isInteger(index)||!node.options[index])return;
    state.path.push({nodeId:state.nodeId,optionIndex:index});
    state.nodeId=node.options[index].next;
    renderWorkspace();
    $('case-step').scrollIntoView({block:'nearest',behavior:'smooth'});
  }

  function exportNotes() {
    const c=state.selected; if(!c)return;
    const node=c.nodes[state.nodeId];
    const lines=[`# M365 GPT — Synthetic incident investigation`,``,`Case: ${c.title}`,`Track: ${c.track}`,`Content reviewed: ${c.reviewedOn}`,`Generated: ${new Date().toISOString()}`,`Status: ${node.type==='outcome'?'Reached an illustrative investigation outcome':'Investigation still in progress'}`,``,`## Evidence and decision trail`,``];
    if(!state.path.length) lines.push('No findings selected yet.');
    for(let i=0;i<state.path.length;i++){
      const step=state.path[i],prev=c.nodes[step.nodeId],option=prev.options[step.optionIndex];
      lines.push(`${i+1}. ${prev.title}`,`   - Selected: ${option.label}`,`   - Why: ${option.reason}`,`   - Safe check: ${prev.safeCheck}`);
    }
    if(node.type==='outcome'){
      lines.push('','## Outcome to verify',node.title,'',node.explanation,'',
        '## Recommended next steps',...node.nextSteps.map(x=>`- ${x}`),'',
        '## Evidence needed',...node.evidenceNeeded.map(x=>`- ${x}`),'',
        '## Validation',...node.validation.map(x=>`- ${x}`),'',
        '## Escalation',node.escalation,'',
        '## Suggested ticket summary',node.ticketSummary);
    } else lines.push('','## Current step',node.title,'',node.prompt);
    lines.push('','## Learner notes',state.notes || '(none)','','## Official documentation',...c.sourceDocs.map(x=>`- ${x}`),'',
      '> Education only. No production tenant evidence was retrieved and no commands were executed. Verify facts, policies and current docs independently before remediation.');
    const blob=new Blob([lines.join('\n')+'\n'],{type:'text/markdown;charset=utf-8'});
    const url=URL.createObjectURL(blob);const anchor=document.createElement('a');anchor.href=url;anchor.download=`m365gpt-${c.id}-incident.md`;document.body.appendChild(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);
  }

  $('case-list').addEventListener('click',e=>{
    const button=e.target.closest('button[data-case]');if(!button)return;
    const next=cases.find(c=>c.id===button.dataset.case);if(!next)return;
    if(state.selected.id!==next.id){state.selected=next;state.nodeId=next.startNode;state.path=[];state.notes='';render();}
  });
  $('case-step').addEventListener('input',e=>{if(e.target.id==='incident-notes')state.notes=e.target.value;});
  $('case-step').addEventListener('click',e=>{
    const el=e.target.closest('button');if(!el)return;
    if(el.hasAttribute('data-option')){choose(Number(el.dataset.option));return;}
    switch(el.dataset.action){
      case 'back':{const step=state.path.pop();if(step){state.nodeId=step.nodeId;renderWorkspace();}break;}
      case 'restart':state.nodeId=state.selected.startNode;state.path=[];renderWorkspace();break;
      case 'export':exportNotes();break;
    }
  });
  render();
})();
