"""A consistent visual system for the Dashboard.

The Dashboard is assembled from many injected components. Each one brought its
own button, card and type sizes, and several controls fell back to the browser's
unstyled defaults. This layer is injected last and only adjusts presentation:
it never hides, moves or removes an element, so everything the components
render stays visible where they put it.

Baseline rules use ``:where()`` and therefore have zero specificity. They only
apply where a component did not style a property itself.
"""

from __future__ import annotations


_DESIGN_CSS = r"""
:root{--ew-radius:8px;--ew-radius-lg:12px;--ew-control:32px;--ew-control-sm:28px;
  --ew-text-xs:11px;--ew-text-sm:12px;--ew-text:13px;--ew-text-md:14px;--ew-text-lg:16px;
  --ew-focus:0 0 0 3px color-mix(in srgb,var(--selected) 32%,transparent);
  --ew-hover:color-mix(in srgb,var(--panel2) 86%,var(--selected) 14%);
  --ew-warn-bg:color-mix(in srgb,var(--noncausal) 13%,var(--panel));
  --ew-warn-border:color-mix(in srgb,var(--noncausal) 52%,var(--border));
  --ew-danger-bg:color-mix(in srgb,var(--danger) 12%,var(--panel));
  --ew-ok:var(--causal)}
html,body{-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}

/* Controls that no component styled: one secondary button style everywhere. */
:where(#app,dialog) :where(button:not([role=tab])){min-height:var(--ew-control);padding:6px 12px;border:1px solid var(--border);
  border-radius:var(--ew-radius);background:var(--panel2);color:var(--text);font-size:var(--ew-text);font-weight:550;line-height:1.25;
  cursor:pointer;transition:background-color .12s ease,border-color .12s ease,color .12s ease}
:where(#app,dialog) :where(button:not([role=tab])):hover{border-color:var(--border-strong);background:var(--ew-hover)}
:where(#app,dialog) :where(button:disabled){opacity:.55;cursor:not-allowed}
:where(#app,dialog) :where(select,input:not([type=checkbox]):not([type=radio]):not([type=range])){min-height:var(--ew-control-sm);
  border:1px solid var(--border);border-radius:var(--ew-radius);background:var(--panel2);color:var(--text);font-size:var(--ew-text)}
:where(#app,dialog) :where(summary){cursor:pointer}
#app :is(button,select,input,summary):focus-visible{outline:none;box-shadow:var(--ew-focus)}

/* Header: one control height, one type size. */
#app>header{gap:8px}
/* Export feedback must not wrap the header and resize the graph being exported. */
#finished-actions{position:relative}
#gif-notice{position:absolute;top:100%;right:0;z-index:1;pointer-events:none;
  width:max-content;max-width:min(230px,80vw);padding:3px 7px;border-radius:var(--ew-radius);
  background:var(--panel);color:var(--muted);font-size:11px}
#gif-notice:empty{display:none}
/* The theme switch sits in the header's own flow on desktop widths, so no
   header control can ever slide underneath it. */
@media(min-width:761px){
  /* Run status stays on the left; actions that wrap stay aligned to the right. */
  #app>header{padding:12px 16px;flex-wrap:wrap;row-gap:8px;min-height:64px;justify-content:flex-end}
  #app>header>.header-metrics{margin-right:auto}
  #app>header>.header-spacer{display:none}
  #app>header #theme-toggle{position:static;order:99;margin-left:2px;flex:none}
}
#app>header :is(button,.icon-btn){height:var(--ew-control);min-height:var(--ew-control);padding:0 11px;border:1px solid var(--border);
  border-radius:var(--ew-radius);background:var(--panel2);color:var(--text);font-size:var(--ew-text-sm);font-weight:600;
  display:inline-flex;align-items:center;justify-content:center;gap:6px;white-space:nowrap}
#app>header :is(button,.icon-btn):hover{border-color:var(--border-strong);background:var(--ew-hover)}
#app>header #download-gif{color:var(--selected);border-color:color-mix(in srgb,var(--selected) 45%,var(--border))}
#app>header .search-wrap{flex:1 1 150px;width:auto;max-width:320px;min-width:140px}
#app>header .search-wrap input{height:var(--ew-control);padding-block:0;font-size:var(--ew-text)}
#app>header .metric-pill,#app>header #status{height:26px;display:inline-flex;align-items:center;gap:6px;font-size:var(--ew-text-sm)}
#app>header .metric-pill{flex:none;padding:0 10px}
@media(min-width:761px){#app>header .header-metrics{flex:0 0 auto;min-width:0}}
@media(max-width:760px){#app>header .header-metrics{flex:1 1 100%;flex-wrap:wrap;row-gap:6px;min-width:0}}
#app>header .header-spacer{flex:0 1 auto}

/* Graph toolbar and the rows beneath it. */
#graph-panel .panel-bar{gap:8px}
#graph-panel .panel-bar :is(.graph-actions button,select){height:30px;min-height:30px;font-size:var(--ew-text-sm);color:var(--text)}
#graph-panel .panel-bar .graph-actions button{padding:0 10px;font-weight:550}
#graph-panel .graph-file-filter{font-size:var(--ew-text-sm)}
#execweave-workflow-controls :is(button,select){height:30px;min-height:30px;padding-block:0;font-size:var(--ew-text-sm);border-radius:var(--ew-radius)}
#execweave-workflow-controls button{display:inline-flex;align-items:center;font-weight:600}
#execweave-handoff-alerts .execweave-handoff-alert{display:inline-flex;align-items:center;gap:8px;min-height:30px;padding:4px 12px 4px 8px;
  border:1px solid var(--ew-warn-border);border-radius:999px;background:var(--ew-warn-bg);color:var(--text);font-size:var(--ew-text-sm);font-weight:600}
#execweave-handoff-alerts .execweave-handoff-alert::before{content:"!";display:inline-grid;place-items:center;flex:none;width:18px;height:18px;
  border-radius:50%;background:var(--noncausal);color:var(--panel);font-size:11px;font-weight:800}
#execweave-handoff-alerts .execweave-handoff-alert:hover{outline:none;border-color:var(--noncausal)}

/* Inspector: cards and headings at one scale. */
#inspector{padding:16px}
/* With nothing selected the side panel shows the latest activity (time and
   transition). Once an item is selected it shows only that item. */
#app #inspector:has(#details-empty:not([hidden])) .inspector-section:first-child{display:block!important}
#app #inspector:not(:has(#details-empty:not([hidden]))) .inspector-section:first-child+.inspector-section{margin-top:0;padding-top:0;border-top:0}
#app :is(#inspector,#execweave-agent-conversations,#execweave-advanced) button:not([role=tab]){font-size:var(--ew-text)}
#inspector .eyebrow{font-size:var(--ew-text-xs);letter-spacing:.08em}
#inspector .current-title{font-size:var(--ew-text-lg);font-weight:650}
#inspector :is(h2,h3){letter-spacing:0}
#execweave-run-guide>summary,#execweave-run-assessment>h2,#execweave-run-assessment>h3{font-size:var(--ew-text-md);font-weight:650}
#execweave-run-guide{border-radius:var(--ew-radius-lg)}
:is(#execweave-run-assessment,#execweave-delivery-status) .run-assessment-card{border-radius:10px;padding:10px 12px;background:var(--panel2)}
#execweave-delivery-status>details>summary{font-size:var(--ew-text-sm);color:var(--muted)}

/* Selecting a Raw JSON log row shows that event's JSON in the inspector. Node
   and edge metadata stay folded away, as in the original inspector. */
#app #inspector .raw-toggle[open]{display:block!important}

/* Live logs: one-line timestamps and calm rows. */
.activity-row>:first-child,.raw-row>:nth-child(2){white-space:nowrap;font-variant-numeric:tabular-nums}
.activity-row{font-size:var(--ew-text-sm)}
@media(min-width:981px){.activity-head,.activity-row{grid-template-columns:112px 96px 170px minmax(220px,1fr) 150px}}
@media(min-width:761px) and (max-width:980px){.activity-head,.activity-row{grid-template-columns:104px 82px 130px minmax(180px,1fr) 100px}}
.activity-toolbar :is(.log-tabs,.filter-group) button{font-size:var(--ew-text-sm)}

/* Shared page chrome for the conversation and advanced views. */
.execweave-page-head h1{font-size:20px;font-weight:700;letter-spacing:-.01em;margin:0}
.execweave-page-lede{margin:6px 0 20px;color:var(--muted);font-size:var(--ew-text)}
.execweave-empty-note{margin:0;color:var(--muted);font-size:var(--ew-text)}

/* The history and content dialogs follow the same surface style. */
dialog{border:1px solid var(--border);border-radius:var(--ew-radius-lg);background:var(--panel);color:var(--text);
  box-shadow:0 24px 60px rgba(0,0,0,.35)}
dialog::backdrop{background:rgba(5,10,18,.55);backdrop-filter:blur(2px)}
"""


def inject_dashboard_design(html: str) -> str:
    if 'id="execweave-dashboard-design"' in html:
        return html
    if "</head>" not in html:
        raise RuntimeError("Dashboard design requires the shared HTML shell")
    # In <head> so the first layout, and the graph's first fit, already use it.
    style = '<style id="execweave-dashboard-design">' + _DESIGN_CSS + "</style>"
    return html.replace("</head>", style + "\n</head>", 1)
