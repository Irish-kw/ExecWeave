"""Tabs for the existing execution Dashboard.

The Execution graph tab keeps the original graph, toolbar, alerts and logs in
place. Its side panel is reserved for the latest activity and the selected
item; run-level summaries (assessment, delivery checks and the role guide) are
shown in Run overview. The other tabs add a readable agent conversation thread
and an Advanced area for tools the original layout did not have.
"""

from __future__ import annotations


_TABS_CSS = r"""
/* The tab row is reserved from the first paint, before the script inserts the
   tab bar, so the graph is first fitted to its final size. */
html #app{grid-template-rows:minmax(64px,auto) 44px minmax(0,1fr) var(--activity-height,230px)!important}
html #app>header{grid-row:1}
html #app>#graph-panel,html #app>#inspector{grid-row:3}
html #app>#activity-panel{grid-row:4}
#execweave-dashboard-tabs{grid-row:2;grid-column:1/-1;display:flex;align-items:stretch;gap:2px;min-width:0;overflow-x:auto;
  background:var(--panel);border-bottom:1px solid var(--border);padding:0 12px}
#execweave-dashboard-tabs [role=tab]{position:relative;display:inline-flex;align-items:center;gap:8px;height:100%;padding:0 14px;
  border:0;background:transparent;color:var(--muted);font-size:13px;font-weight:600;cursor:pointer;white-space:nowrap}
#execweave-dashboard-tabs [role=tab]:hover{color:var(--text)}
#execweave-dashboard-tabs [role=tab][aria-selected=true]{color:var(--text)}
#execweave-dashboard-tabs [role=tab][aria-selected=true]::after{content:"";position:absolute;left:10px;right:10px;bottom:-1px;height:2px;
  border-radius:2px 2px 0 0;background:var(--selected)}
#execweave-dashboard-tabs [role=tab]:focus-visible{outline:2px solid var(--selected);outline-offset:-4px;border-radius:8px}
#execweave-execution-graph{display:contents}
#execweave-execution-graph[hidden]{visibility:hidden;pointer-events:none}
#execweave-execution-graph>#graph-panel{grid-row:3}
#execweave-execution-graph>#inspector{grid-row:3}
#execweave-execution-graph>#activity-panel{grid-row:4}
#execweave-agent-conversations,#execweave-run-overview,#execweave-advanced{grid-row:3/-1;grid-column:1/-1;z-index:1;min-width:0;min-height:0;overflow:auto;
  background:var(--bg);padding:clamp(16px,3vw,32px)}
:is(#execweave-agent-conversations,#execweave-run-overview,#execweave-advanced)[hidden]{display:none}
.execweave-overview{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(280px,1fr);gap:20px clamp(18px,3vw,32px);align-items:start}
.execweave-overview>.execweave-page-head{grid-column:1/-1}
.execweave-overview-main,.execweave-overview-side{display:grid;gap:16px;min-width:0}
.execweave-overview-main>*,.execweave-overview-side>*{margin:0!important;padding:clamp(16px,2vw,22px);background:var(--panel);
  border:1px solid var(--border);border-radius:12px}
.execweave-overview-side{position:sticky;top:0}
.execweave-tab-content{max-width:1120px;margin-inline:auto}
#execweave-advanced .execweave-tab-content{display:grid;grid-template-columns:minmax(160px,200px) minmax(0,1fr);gap:0 clamp(18px,3vw,36px);align-items:start}
#execweave-advanced .execweave-page-head{grid-column:1/-1}
#execweave-advanced-nav{position:sticky;top:0;display:grid;gap:2px}
#execweave-advanced-nav [role=tab]{font:inherit;font-size:13px;text-align:left;color:var(--muted);border:0;background:transparent;
  padding:9px 12px;border-radius:8px;cursor:pointer}
#execweave-advanced-nav [role=tab]:hover{color:var(--text);background:var(--panel2)}
#execweave-advanced-nav [role=tab][aria-selected=true]{font-weight:650;color:var(--text);background:var(--panel2);
  box-shadow:inset 3px 0 0 var(--selected)}
.execweave-advanced-section{min-width:0;margin:0;padding:clamp(16px,2vw,24px);background:var(--panel);border:1px solid var(--border);border-radius:12px}
.execweave-advanced-section[hidden]{display:none!important}
.execweave-advanced-section>h2{font-size:16px;font-weight:650;margin:0 0 4px}
.execweave-advanced-section>.execweave-section-lede{margin:0 0 16px;color:var(--muted);font-size:13px}
.execweave-advanced-controls{display:flex;align-items:center;flex-wrap:wrap;gap:8px;min-width:0}
.execweave-advanced-controls[hidden]{display:none}
.execweave-advanced-controls :is(select,input){height:32px;padding:0 10px}
#execweave-history-choice{max-width:min(100%,450px)}
@media(max-width:760px){
  html #app{grid-template-rows:auto 44px 520px auto 260px!important}
  html #app>#inspector,#execweave-execution-graph>#inspector{grid-row:4}
  html #app>#activity-panel,#execweave-execution-graph>#activity-panel{grid-row:5}
  #app.execweave-tabbed:not([data-dashboard-tab="graph"]){height:100dvh;grid-template-rows:auto 44px minmax(0,1fr)!important}
  #execweave-execution-graph[hidden]{display:none}
  #execweave-advanced .execweave-tab-content,.execweave-overview{grid-template-columns:minmax(0,1fr)}
  .execweave-overview-side{position:static}
  #execweave-advanced-nav{position:static;display:flex;flex-wrap:wrap;gap:4px;margin-bottom:12px}
  #execweave-advanced-nav [role=tab][aria-selected=true]{box-shadow:inset 0 -2px 0 var(--selected)}
}
"""


_TABS_JS = r"""
(()=>{
'use strict';
const byId=id=>document.getElementById(id);
const app=byId('app'),graph=byId('graph-panel'),inspector=byId('inspector'),activity=byId('activity-panel');
if(!app||!graph||!inspector||!activity)return;
const header=app.querySelector(':scope > header');
const make=(tag,text,className)=>{
  const node=document.createElement(tag);
  if(text!==undefined)node.textContent=text;
  if(className)node.className=className;
  return node;
};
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
function tabButton(label,id,controls){
  const control=make('button',label);control.type='button';control.id=id;
  control.setAttribute('role','tab');control.setAttribute('aria-controls',controls);
  return control;
}

const nav=make('nav');nav.id='execweave-dashboard-tabs';nav.setAttribute('role','tablist');
nav.setAttribute('aria-label','Dashboard views');
const ids={graph:'execweave-execution-graph',conversations:'execweave-agent-conversations',
  overview:'execweave-run-overview',advanced:'execweave-advanced'};
const labels={graph:'Execution graph',conversations:'Agent conversations',overview:'Run overview',advanced:'Advanced'};
const panels=new Map(),tabs=new Map();
for(const key of Object.keys(ids)){
  const panel=make('section');panel.id=ids[key];panel.setAttribute('role','tabpanel');
  if(key!=='graph')panel.tabIndex=0;
  const control=tabButton(labels[key],panel.id+'-tab',panel.id);
  control.addEventListener('click',()=>activate(key));
  panel.setAttribute('aria-labelledby',control.id);
  nav.append(control);tabs.set(key,control);panels.set(key,panel);
}
header.after(nav);app.append(...panels.values());
// The original Dashboard keeps its own elements and order.
panels.get('graph').append(graph,inspector,activity);
// Run-level summaries get their own page, so the graph's side panel is left
// for the selected item and the latest activity.
const overview=panels.get('overview'),overviewBody=make('div',undefined,'execweave-tab-content execweave-overview');
const overviewHead=make('div',undefined,'execweave-page-head');
overviewHead.append(make('h1','Run overview'),
  make('p','The outcome of this run, its observation gaps and the roles that took part.','execweave-page-lede'));
const overviewMain=make('div',undefined,'execweave-overview-main'),overviewSide=make('div',undefined,'execweave-overview-side');
overviewBody.append(overviewHead,overviewMain,overviewSide);overview.append(overviewBody);
for(const node of [byId('execweave-delivery-status'),byId('execweave-run-assessment')])if(node)overviewMain.append(node);
const guide=byId('execweave-run-guide');
if(guide){
  overviewSide.append(guide);guide.open=true;
  const showOnGraph=make('button','Show on graph','execweave-button');showOnGraph.type='button';
  showOnGraph.addEventListener('click',()=>activate('graph',true));
  guide.querySelector('.run-guide-selected')?.append(showOnGraph);
}
// Labelled control groups need a role for assistive technology to announce them.
for(const group of app.querySelectorAll('.filter-group[aria-label],.log-tabs[aria-label],.segmented[aria-label]'))
  if(!group.hasAttribute('role'))group.setAttribute('role','group');

const advanced=panels.get('advanced'),advancedBody=make('div',undefined,'execweave-tab-content');
advanced.append(advancedBody);
const advancedHead=make('div',undefined,'execweave-page-head');
advancedHead.append(make('h1','Advanced'),
  make('p','Tools for reading recorded agent history and the evidence behind each handoff.','execweave-page-lede'));
advancedBody.append(advancedHead);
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
function section(id,label,lede,showHeading=true){
  const panel=make('section',undefined,'execweave-advanced-section');panel.id=id;
  panel.setAttribute('role','tabpanel');panel.tabIndex=0;
  const control=tabButton(label,id+'-tab',id);
  control.addEventListener('click',()=>selectSection(id));
  panel.setAttribute('aria-labelledby',control.id);
  if(showHeading)panel.append(make('h2',label),make('p',lede,'execweave-section-lede'));
  sectionButtons.set(id,control);sections.set(id,panel);sectionsNav.append(control);advancedBody.append(panel);
  return panel;
}

const history=section('execweave-advanced-history','Agent history',
  'Open the full recorded history of one agent, independent of the graph selection.');
const historyActions=make('div',undefined,'execweave-advanced-controls');
const historyChoice=make('select');historyChoice.id='execweave-history-choice';historyChoice.setAttribute('aria-label','Agent history');
const historyButton=make('button','Browse recorded history','execweave-button');historyButton.type='button';
historyButton.addEventListener('click',()=>{
  const node=historyNodes.get(historyChoice.value);
  if(node)window.__execweaveHistoryBrowser?.open(node,{followSelection:false});
});
const historyStatus=make('p',undefined,'execweave-empty-note');historyStatus.setAttribute('role','status');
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

// The conversation reader fills this section with its evidence view.
section('execweave-advanced-conversations','Handoff evidence','',false);
bindTabKeys(sectionsNav,sectionButtons,selectSection);
selectSection(history.id);

let current='';
function activate(key,focus=false){
  if(!tabs.has(key))return false;
  if(current===key){if(focus)tabs.get(key).focus();return true}
  current=key;app.dataset.dashboardTab=key;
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
// If the canvas changes size without a window resize (for example the header
// wraps when finished-run actions appear), keep a fitted or following camera
// framed. A manual camera is left exactly where the reader put it.
const canvas=byId('wrap');
if(canvas&&window.ResizeObserver){
  let lastSize='';
  new ResizeObserver(([entry])=>{
    const size=Math.round(entry.contentRect.width)+'x'+Math.round(entry.contentRect.height);
    if(!lastSize||size===lastSize||current!=='graph'||!entry.contentRect.height){lastSize=size;return}
    lastSize=size;
    const mode=document.querySelector('[data-camera].active')?.dataset.camera;
    if(mode==='fit'||mode==='follow')window.__execweaveCore?.setCameraMode?.(mode);
  }).observe(canvas);
}
app.classList.add('execweave-tabbed');
window.__execweaveDashboardTabs={activate,current:()=>current,selectSection};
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
