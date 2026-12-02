"""Tabs and advanced controls for the existing execution Dashboard."""

from __future__ import annotations


_TABS_CSS = r"""
#app.execweave-tabbed{grid-template-rows:64px auto minmax(0,1fr) var(--activity-height,230px)!important}
#app.execweave-tabbed>header{grid-row:1}
#execweave-dashboard-tabs{grid-row:2;grid-column:1/-1;display:flex;align-items:center;gap:5px;flex-wrap:wrap;background:var(--panel);border-bottom:1px solid var(--border);padding:5px 12px}
#execweave-dashboard-tabs button,.execweave-tab-button{color:var(--muted);background:var(--panel);border:1px solid transparent;border-radius:7px;padding:6px 10px;cursor:pointer}
#execweave-dashboard-tabs button[aria-selected="true"],#execweave-dashboard-tabs button:hover,.execweave-tab-button:hover{color:var(--text);background:var(--panel2);border-color:var(--border-strong)}
#execweave-dashboard-tabs button[aria-selected="true"]{color:var(--selected)}
#execweave-execution-graph{display:contents}
#execweave-execution-graph[hidden]{visibility:hidden;pointer-events:none}
#execweave-execution-graph>#graph-panel{grid-row:3;grid-template-rows:46px minmax(0,1fr)}
#execweave-execution-graph>#graph-panel>#wrap{grid-row:2}
#execweave-execution-graph>#inspector{grid-row:3}
#execweave-execution-graph>#activity-panel{grid-row:4}
#execweave-execution-graph #inspector .inspector-section:nth-child(2)>.eyebrow,#execweave-selection-evidence #inspector .inspector-section:nth-child(2)>.eyebrow{display:block!important}
#execweave-execution-graph #details :is(.execweave-history-entry,.execweave-agent-older,.execweave-inference-history,.execweave-tool-occurrences,.execweave-framework-model-output,.execweave-agent-communication,.execweave-content-actions,#execweave-recorded-sources,#execweave-message-handoffs){display:none!important}
#execweave-execution-graph #execweave-runtime-selection{display:none}
#execweave-agent-conversations,#execweave-advanced{grid-row:3/-1;grid-column:1/-1;z-index:1;min-width:0;min-height:0;overflow:auto;background:var(--panel3);padding:clamp(12px,3vw,30px)}
:is(#execweave-agent-conversations,#execweave-advanced)[hidden],#execweave-inspect-selection[hidden]{display:none}
.execweave-tab-content{max-width:1080px;margin-inline:auto}
#execweave-advanced h1,#execweave-agent-conversations h1{font-size:1.35rem;margin:0 0 14px}
#execweave-advanced .execweave-tab-content{display:grid;grid-template-columns:minmax(155px,190px) minmax(0,1fr);gap:0 clamp(18px,3vw,40px);align-items:start}
#execweave-advanced h1{grid-column:1/-1;margin-bottom:20px}
#execweave-advanced-nav{position:sticky;top:0;display:grid;gap:3px}
#execweave-advanced-nav button{font:inherit;text-align:left;color:var(--muted);border:0;border-inline-start:3px solid transparent;background:transparent;padding:8px 10px;border-radius:4px;cursor:pointer}
#execweave-advanced-nav button:hover{color:var(--text);background:var(--panel2)}
#execweave-advanced-nav button[aria-selected=true]{font-weight:600;color:var(--selected);border-color:var(--selected);background:var(--panel2)}
.execweave-advanced-section{min-width:0;margin:0;padding:clamp(14px,2vw,24px);background:var(--panel);border:1px solid var(--border);border-radius:8px}
.execweave-advanced-section h2{font-size:1.1rem;margin:0 0 16px}
.execweave-advanced-section h3{font-size:.95rem;margin:0 0 8px}
.execweave-advanced-section[hidden]{display:none!important}
#execweave-advanced-filters .filter-section{padding:12px 0 18px;border-bottom:1px solid var(--border);margin-bottom:14px}
#execweave-advanced-filters .search-wrap{order:0}
.execweave-advanced-controls>button,.execweave-advanced-section>.execweave-tab-button{background:var(--panel2);border:1px solid var(--border-strong);color:var(--text);padding:6px 10px;border-radius:6px;cursor:pointer}
.execweave-advanced-controls{display:flex;align-items:center;flex-wrap:wrap;gap:8px;min-width:0}
.execweave-advanced-controls .search-wrap{width:min(370px,100%);min-width:0}
.execweave-advanced-controls input,.execweave-advanced-controls select{max-width:100%;padding:6px 8px;border:1px solid var(--border-strong);border-radius:7px;color:var(--text);background:var(--panel2)}
.execweave-advanced-controls .search-wrap input{width:100%;padding-inline-start:30px}
.execweave-advanced-controls .filter-group{display:flex;margin:0;flex-wrap:wrap}
.execweave-advanced-controls[hidden],.execweave-advanced-controls .filter-group[hidden]{display:none}
#execweave-workflow-controls{padding:0;border:0}
#execweave-advanced-filters #execweave-workflow-controls{margin:10px 0 0}
#execweave-workflow-controls label{color:var(--muted);font-size:12px}
#execweave-run-evidence>.execweave-advanced-controls{margin-bottom:16px}
#execweave-history-choice{max-width:min(100%,450px)}
#execweave-selection-evidence #inspector>.inspector-section:first-child{display:none}
#execweave-selection-evidence #inspector>.inspector-section+.inspector-section{padding-top:0;border-top:0;margin-top:0}
#execweave-selection-evidence>#inspector{padding:0;max-height:none;overflow:visible;border:0}
#execweave-selection-evidence #inspector .raw-toggle{display:block!important}
#execweave-selection-evidence #inspector .inspector-section:nth-child(2)>.eyebrow,#execweave-selection-evidence #execweave-inspect-selection{display:none!important}
#execweave-run-evidence #execweave-handoff-alerts:not([hidden]){display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
@media(max-width:760px){
  #app.execweave-tabbed{grid-template-rows:auto auto 520px auto 260px!important}
  #execweave-execution-graph>#inspector{grid-row:4}
  #execweave-execution-graph>#activity-panel{grid-row:5}
  #app.execweave-tabbed:not([data-dashboard-tab="graph"]){height:100dvh;grid-template-rows:auto auto minmax(0,1fr)!important}
  #execweave-execution-graph[hidden]{display:none}
  #execweave-advanced .execweave-tab-content{grid-template-columns:minmax(0,1fr)}
  #execweave-advanced-nav{position:static;display:flex;flex-wrap:wrap;gap:3px;margin-bottom:12px}
  #execweave-advanced-nav button{padding:6px 8px;border-inline-start:0;border-bottom:2px solid transparent}
  #execweave-workflow-summary{flex-basis:100%}
}
"""


_TABS_JS = r"""
(()=>{
'use strict';
const byId=id=>document.getElementById(id);
const app=byId('app'),graph=byId('graph-panel'),inspector=byId('inspector'),activity=byId('activity-panel');
if(!app||!graph||!inspector||!activity)return;
const header=app.querySelector(':scope > header');
const make=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node};
function button(label,action){
  const control=make('button',label);control.type='button';control.className='execweave-tab-button';
  control.addEventListener('click',action);return control;
}
function move(target,...nodes){
  for(const node of nodes)if(node)target.append(node);
}
function bindTabKeys(list,buttons,choose){
  list.addEventListener('keydown',event=>{
    const items=[...buttons.keys()],index=items.findIndex(key=>buttons.get(key)===event.target);
    if(index<0)return;
    const vertical=list.getAttribute('aria-orientation')==='vertical';
    const previous=vertical?'ArrowUp':'ArrowLeft',next=vertical?'ArrowDown':'ArrowRight';
    const key={Home:items[0],End:items.at(-1),
      [previous]:items[(index+items.length-1)%items.length],[next]:items[(index+1)%items.length]}[event.key];
    if(key){event.preventDefault();choose(key);buttons.get(key).focus()}
  });
}
const nav=make('nav');nav.id='execweave-dashboard-tabs';nav.setAttribute('role','tablist');
nav.setAttribute('aria-label','Dashboard views');
const panels=new Map([
  ['graph',make('section')],
  ['conversations',make('section')],
  ['advanced',make('section')],
]);
const ids={graph:'execweave-execution-graph',conversations:'execweave-agent-conversations',advanced:'execweave-advanced'};
const labels={graph:'Execution graph',conversations:'Agent conversations',advanced:'Advanced'};
const tabs=new Map();
for(const [key,panel] of panels){
  panel.id=ids[key];panel.setAttribute('role','tabpanel');
  if(key!=='graph')panel.tabIndex=0;
  const control=button(labels[key],()=>activate(key));
  control.id=panel.id+'-tab';control.setAttribute('role','tab');
  control.setAttribute('aria-controls',panel.id);panel.setAttribute('aria-labelledby',control.id);
  nav.append(control);tabs.set(key,control);
}
header.after(nav);app.append(...panels.values());
const graphView=panels.get('graph');
graphView.append(graph,inspector,activity);
const advanced=panels.get('advanced'),advancedBody=make('div');advancedBody.className='execweave-tab-content';
advanced.append(advancedBody);advancedBody.append(make('h1','Advanced'));
const sectionsNav=make('nav');sectionsNav.id='execweave-advanced-nav';
sectionsNav.setAttribute('role','tablist');sectionsNav.setAttribute('aria-label','Advanced tools');
const narrow=window.matchMedia('(max-width:760px)');
const setOrientation=()=>sectionsNav.setAttribute('aria-orientation',narrow.matches?'horizontal':'vertical');
setOrientation();narrow.addEventListener('change',setOrientation);
advancedBody.append(sectionsNav);
const sectionButtons=new Map(),sections=new Map();
function selectSection(id){
  for(const [key,panel] of sections){
    const selected=key===id,control=sectionButtons.get(key);
    panel.hidden=!selected;control.setAttribute('aria-selected',String(selected));control.tabIndex=selected?0:-1;
  }
  advanced.scrollTop=0;
}
function section(id,label,showHeading=true){
  const panel=make('section');panel.id=id;panel.className='execweave-advanced-section';
  panel.setAttribute('role','tabpanel');panel.tabIndex=0;
  const control=button(label,()=>selectSection(id));control.id=id+'-tab';
  control.setAttribute('role','tab');control.setAttribute('aria-controls',id);
  panel.setAttribute('aria-labelledby',control.id);
  if(showHeading)panel.append(make('h2',label));
  sectionButtons.set(id,control);sections.set(id,panel);sectionsNav.append(control);advancedBody.append(panel);
  return panel;
}

const filters=section('execweave-advanced-filters','Filters');
const graphGroup=make('div');graphGroup.className='filter-section';graphGroup.append(make('h3','Graph'));
const graphFilters=make('div');graphFilters.className='execweave-advanced-controls';
const activityFilters=activity.querySelector('.filter-group');
move(graphFilters,header.querySelector('.search-wrap'),graph.querySelector('.graph-file-filter'));
const workflow=byId('execweave-workflow-controls'),viewSelect=workflow?.querySelector('select');
if(viewSelect){
  viewSelect.id='execweave-graph-view';
  const label=make('label','Graph view');label.htmlFor=viewSelect.id;viewSelect.before(label);
}
move(graphGroup,graphFilters,workflow);
const activityGroup=make('div');activityGroup.className='filter-section';
const activityControls=make('div');activityControls.className='execweave-advanced-controls';
move(activityControls,activityFilters);
activityGroup.append(make('h3','Activity log'),activityControls);
if(activityFilters){
  activityFilters.setAttribute('role','group');
  activityFilters.addEventListener('click',event=>{
    if(event.target.closest('button[data-filter]')&&!byId('raw-log').hidden)
      activity.querySelector('[data-log-mode="structured"]')?.click();
  },true);
}
filters.append(graphGroup,activityGroup,button('View execution graph',()=>activate('graph',true)));

const history=section('execweave-advanced-history','Agent history');
const runEvidence=section('execweave-run-evidence','Run evidence');
const actions=make('div');actions.className='execweave-advanced-controls';
for(const id of ['execweave-explore-run','execweave-runtime-launcher','execweave-content-health-launcher','execweave-share-launcher'])move(actions,byId(id));
const alerts=byId('execweave-handoff-alerts');
alerts?.addEventListener('click',event=>{
  if(event.target.closest('button')&&current==='advanced')activate('graph',true);
},true);
const guide=byId('execweave-run-guide');
if(guide)guide.open=false;
move(runEvidence,actions,alerts,guide,byId('execweave-delivery-status'),byId('execweave-run-assessment'));

const historyActions=make('div');historyActions.className='execweave-advanced-controls';
const historyChoice=make('select');historyChoice.id='execweave-history-choice';historyChoice.setAttribute('aria-label','Agent history');
const historyButton=button('Browse recorded history',()=>{
  const node=historyNodes.get(historyChoice.value);
  if(node)window.__execweaveHistoryBrowser?.open(node,{followSelection:false});
});
const historyStatus=make('p');historyStatus.setAttribute('role','status');
historyActions.append(historyChoice,historyButton);history.append(historyActions,historyStatus);
let historyNodes=new Map(),historySignature='';
function updateHistory(){
  if(current!=='advanced')return;
  const core=window.__execweaveCore,entries=window.__execweaveDashboard?.agentPanel?.getEntries?.()||[];
  const raw=core?.getGraph?.()||window.__execweaveStaticGraph||{};
  const byAgentId=new Map((raw.nodes||[]).filter(node=>node.type==='agent').map(node=>[node.id,node]));
  const choices=new Map();
  for(const entry of entries){
    const preview=entry?.conversation_preview,id=entry?.source_id;
    if(typeof id!=='string'||!id||!Array.isArray(preview?.messages)||!preview.messages.length||choices.has(id))continue;
    const node=byAgentId.get(id);
    const label=node?.name||preview.agent_path||id;
    const path=preview.agent_path&&preview.agent_path!==label?preview.agent_path:'';
    choices.set(id,{node:node||{id,type:'agent',name:label},label:[label,path].filter(Boolean).join(' · ')});
  }
  const labelsUsed=new Map();
  for(const {label} of choices.values())labelsUsed.set(label,1+(labelsUsed.get(label)||0));
  const options=[...choices].map(([id,{label}])=>[id,labelsUsed.get(label)>1?label+' · '+id:label]);
  const key=JSON.stringify(options);
  historyNodes=new Map([...choices].map(([id,{node}])=>[id,node]));
  if(key===historySignature)return;
  historySignature=key;
  const picked=historyChoice.value;
  historyChoice.replaceChildren(...options.map(([id,name])=>{const option=make('option',name);option.value=id;return option}));
  if(historyNodes.has(picked))historyChoice.value=picked;
  historyStatus.textContent=options.length?'':'This run has no published agent history yet.';
  historyStatus.hidden=Boolean(options.length);
  historyActions.hidden=!options.length;
}

section('execweave-advanced-conversations','Handoff evidence',false);
const selection=section('execweave-selection-evidence','Selection evidence');
const selectionEmpty=byId('details-empty'),detailTitle=selectionEmpty?.parentElement?.querySelector('.eyebrow');
if(detailTitle)detailTitle.textContent='Details';
const inspectSelection=button('Inspect in Advanced',()=>{
  activate('advanced');
  selectSection(selection.id);sectionButtons.get(selection.id).focus();
});
inspectSelection.id='execweave-inspect-selection';
const inspectorHeading=selectionEmpty?.parentElement;
inspectorHeading?.insertBefore(inspectSelection,byId('details'));
function syncSelection(){
  inspectSelection.hidden=!selectionEmpty?.hidden;
}
if(selectionEmpty)new MutationObserver(syncSelection).observe(selectionEmpty,{attributes:true,attributeFilter:['hidden']});
syncSelection();
const selectOnGraph=button('Select on execution graph',()=>activate('graph',true));
selection.append(selectOnGraph);
guide?.querySelector('.run-guide-selected')?.append(button('View selection evidence',()=>{
  selectSection(selection.id);sectionButtons.get(selection.id).focus();
}));
bindTabKeys(sectionsNav,sectionButtons,selectSection);
selectSection(filters.id);
activity.querySelector('[data-log-mode="raw"]')?.click();
if(window.__execweaveStaticMode){
  const empty=byId('raw-rows')?.querySelector('.empty-activity');
  if(empty)empty.textContent='The raw event log is available in events.jsonl in the saved run folder.';
}

let current='';
function activate(key,focus=false){
  if(!tabs.has(key))return false;
  if(current===key){if(focus)tabs.get(key).focus();return true}
  current=key;app.dataset.dashboardTab=key;
  if(key==='advanced')selection.insertBefore(inspector,selectOnGraph);
  else graphView.insertBefore(inspector,activity);
  for(const [name,panel] of panels){
    const selected=name===key;panel.hidden=!selected;panel.inert=!selected;
    tabs.get(name).setAttribute('aria-selected',String(selected));tabs.get(name).tabIndex=selected?0:-1;
  }
  if(focus)tabs.get(key).focus();
  if(key==='advanced')updateHistory();
  window.dispatchEvent(new CustomEvent('execweave:dashboard-tab',{detail:{tab:key}}));
  return true;
}
bindTabKeys(nav,tabs,activate);
window.addEventListener('execweave:conversation-sync',updateHistory);
app.classList.add('execweave-tabbed');
window.__execweaveDashboardTabs={activate,current:()=>current};
activate('graph');
})();
"""


def inject_dashboard_tabs(html: str) -> str:
    """Keep the original graph layout and add the conversation and advanced views."""
    if 'id="execweave-dashboard-tab-script"' in html:
        return html
    if "</head>" not in html or "</body>" not in html:
        raise RuntimeError("Dashboard tabs require the shared HTML shell")
    return html.replace(
        "</head>", '<style id="execweave-dashboard-tab-style">' + _TABS_CSS + "</style></head>", 1
    ).replace(
        "</body>", '<script id="execweave-dashboard-tab-script">' + _TABS_JS + "</script></body>", 1
    )
