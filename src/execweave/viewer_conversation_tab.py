"""A run transcript and its evidence in the existing Dashboard shell."""

from .viewer_conversation_rows import CONVERSATION_ROWS_JS


_STYLE = """
.run-transcript{max-width:960px;margin:0 auto}
.run-transcript [hidden]{display:none!important}
.run-transcript .transcript-head{display:flex;align-items:flex-end;justify-content:space-between;gap:12px 24px;flex-wrap:wrap;margin-bottom:16px}
.run-transcript h1,.run-transcript h2{margin:0;font-size:20px;font-weight:700;letter-spacing:-.01em}
.run-transcript h2{font-size:16px;font-weight:650}
.run-transcript .transcript-summary{margin:4px 0 0;color:var(--muted);font-size:13px}
.run-transcript .transcript-summary .attention{color:var(--noncausal);font-weight:600}
.run-transcript .transcript-tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.run-transcript .transcript-tools label{color:var(--muted);font-size:12px}
.run-transcript .transcript-search{position:relative}
.run-transcript .transcript-search::before{content:"\\2315";position:absolute;left:10px;top:50%;transform:translateY(-52%);color:var(--muted);pointer-events:none}
.run-transcript .transcript-search input{width:min(260px,60vw);height:32px;padding:0 10px 0 28px}
.run-transcript select.transcript-control{height:32px;max-width:min(280px,80vw);padding:0 8px}
.run-transcript .transcript-note{display:flex;gap:8px;align-items:flex-start;font-size:13px;color:var(--text);margin:0 0 14px;padding:10px 12px;
  border:1px solid var(--border);border-radius:10px;background:var(--panel2)}
.run-transcript .transcript-note::before{content:"i";flex:none;display:grid;place-items:center;width:18px;height:18px;border-radius:50%;
  background:var(--border-strong);color:var(--panel);font-size:11px;font-weight:800;font-style:normal}
.run-transcript .transcript-note:empty{display:none}
.run-transcript .transcript-list:not(:empty){background:var(--panel);border:1px solid var(--border);border-radius:12px;margin-bottom:14px;padding:6px 0}
.run-transcript .transcript-row{display:grid;grid-template-columns:36px minmax(0,1fr);gap:0 12px;padding:10px 18px;overflow-wrap:anywhere}
.run-transcript .transcript-row[hidden]{display:none}
.run-transcript .transcript-row:hover{background:color-mix(in srgb,var(--panel2) 70%,transparent)}
.run-transcript .transcript-row+.transcript-row:not(.is-continued){border-top:1px solid color-mix(in srgb,var(--border) 70%,transparent)}
.run-transcript .transcript-row.is-continued{padding-top:0}
.run-transcript .transcript-row.is-continued .transcript-meta,.run-transcript .transcript-row.is-continued .transcript-avatar{display:none}
.run-transcript .transcript-avatar{grid-row:1/span 4;width:32px;height:32px;margin-top:2px;border-radius:50%;display:grid;place-items:center;
  background:var(--avatar,var(--node-other));color:#fff;font-size:12px;font-weight:700;letter-spacing:.02em;user-select:none}
.run-transcript .transcript-row>:not(.transcript-avatar){grid-column:2}
.run-transcript .transcript-meta{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 10px;min-width:0}
.run-transcript .transcript-route{font-size:14px;font-weight:650}
.run-transcript .transcript-route .arrow{color:var(--muted);font-weight:500}
.run-transcript .transcript-route .alias{margin-left:4px;padding:1px 6px;border-radius:6px;background:var(--panel2);color:var(--muted);
  font-size:11px;font-weight:500;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;display:inline-block;max-width:18ch;
  overflow:hidden;text-overflow:ellipsis;white-space:nowrap;vertical-align:middle;line-height:1.5}
.run-transcript time{color:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}
.run-transcript .transcript-state{display:inline-flex;align-items:center;gap:5px;color:var(--muted);font-size:12px}
.run-transcript .transcript-state[data-tone]::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.run-transcript .transcript-state[data-tone=warn]{color:var(--noncausal);font-weight:600}
.run-transcript .transcript-state[data-tone=danger]{color:var(--danger);font-weight:600}
.run-transcript .transcript-state[data-tone=ok]{color:var(--muted)}
.run-transcript .transcript-state[data-tone=ok]::before{background:var(--causal)}
.run-transcript .transcript-body,.run-transcript .hook-body{margin:3px 0 0;white-space:pre-wrap;font-size:14px;line-height:1.6;color:var(--text)}
.run-transcript .transcript-row:not(.is-open) .transcript-body{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:6;overflow:hidden}
.run-transcript .transcript-row[data-role=user] .transcript-body{padding:8px 12px;border-radius:10px;background:color-mix(in srgb,var(--selected) 10%,var(--panel2))}
.run-transcript .transcript-row .transcript-note{margin:4px 0 0;padding:6px 10px;font-size:13px;color:var(--muted)}
.run-transcript .transcript-row .transcript-note::before{display:none}
.run-transcript .transcript-more{justify-self:start;min-height:0;margin-top:4px;padding:0;border:0;background:none;color:var(--selected);font-size:13px;font-weight:600}
.run-transcript .transcript-more:hover{background:none;text-decoration:underline}
.run-transcript .transcript-control{min-height:32px;padding:0 12px;border:1px solid var(--border);border-radius:8px;background:var(--panel2);color:var(--text)}
.run-transcript>.transcript-control{display:block;margin:0 auto 14px}
.run-transcript button,.run-transcript summary{cursor:pointer}
.run-transcript>details{border:1px solid var(--border);border-radius:12px;background:var(--panel);padding:10px 14px}
.run-transcript>details>summary{font-size:13px;font-weight:600;color:var(--muted)}
.run-transcript>details[open]>summary{margin-bottom:8px}
.run-transcript>details .transcript-list{border:0;margin:0;padding:0}
.run-transcript .transcript-evidence{margin:8px 0 0;color:var(--muted);font-size:12px}
.run-transcript .transcript-evidence>summary{font-weight:600}
.run-transcript .transcript-evidence p,.run-transcript .transcript-evidence ul{margin:6px 0}
.run-transcript .transcript-evidence .transcript-body{font-size:13px;-webkit-line-clamp:none;display:block}
.run-transcript .transcript-empty{padding:28px;text-align:center;color:var(--muted);font-size:13px}
""".strip()


_SCRIPT = r"""
(() => {
'use strict';
const primary = document.getElementById('execweave-agent-conversations');
const advanced = document.getElementById('execweave-advanced-conversations');
const core = window.__execweaveCore;
if (!primary || !advanced || !core) return;

/* CONVERSATION_ROWS */

const statuses = {
  received:'Receive observed', missing:'Receive not observed', unknown:'Receive unverified',
  failed:'Delivery failure recorded', returned:'Result returned',
};
const batchSize = 40;
const dateFormat = new Intl.DateTimeFormat(undefined, {
  month:'short', day:'numeric', hour:'2-digit', minute:'2-digit', second:'2-digit',
});
const make = (tag, text, className) => {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  if (className) element.className = className;
  return element;
};
const button = (label, action) => {
  const item = make('button', label, 'transcript-control');
  item.type = 'button'; item.onclick = action;
  return item;
};
const primaryView = make('section', '', 'run-transcript');
const advancedView = make('section', '', 'run-transcript');
const primaryStatus = make('p', '', 'transcript-note'), advancedStatus = make('p', '', 'transcript-note');
const transcript = make('div', '', 'transcript-list'), evidence = make('div', '', 'transcript-list');
const hookDetails = make('details'), hookSummary = make('summary'), hookList = make('div', '', 'transcript-list');
const hookMore = button('Show more observations', () => { hookLimit += batchSize; showHooks(); });
hookDetails.hidden = true;
hookDetails.append(hookSummary, hookList, hookMore);
hookDetails.addEventListener('toggle', showHooks);
const pair = make('select', '', 'transcript-control'), pairLabel = make('label', 'Agent pair');
pair.id = 'execweave-transcript-pair';
pairLabel.htmlFor = pair.id;
const tools = make('div', '', 'transcript-tools');
const primaryMore = button('Show more messages', () => { primaryLimit += batchSize; showPrimary(); });
const advancedMore = button('Show more handoffs', () => { advancedLimit += batchSize; showAdvanced(); });
tools.append(pairLabel, pair);
// Reading aids for the transcript: a summary, a text filter and a thread filter.
const summary = make('p', '', 'transcript-summary');
const search = make('input'); search.type = 'search'; search.placeholder = 'Search messages';
search.setAttribute('aria-label', 'Search messages');
const searchWrap = make('div', '', 'transcript-search'); searchWrap.append(search);
const thread = make('select', '', 'transcript-control'); thread.setAttribute('aria-label', 'Conversation');
const primaryTools = make('div', '', 'transcript-tools'); primaryTools.append(searchWrap, thread);
const primaryTitle = make('div'); primaryTitle.append(make('h1', 'Agent conversations'), summary);
const primaryHead = make('div', '', 'transcript-head'); primaryHead.append(primaryTitle, primaryTools);
const noMatch = make('p', 'No messages match this filter.', 'transcript-empty'); noMatch.hidden = true;
const advancedTitle = make('div');
advancedTitle.append(make('h2', 'Handoff evidence'),
  make('p', 'Each handoff with the send, receive and source records behind it.', 'transcript-summary'));
const advancedHead = make('div', '', 'transcript-head'); advancedHead.append(advancedTitle, tools);
primaryView.append(primaryHead, primaryStatus, transcript, noMatch, primaryMore, hookDetails);
advancedView.append(advancedHead, advancedStatus, evidence, advancedMore);
primary.append(primaryView); advanced.append(advancedView);
search.addEventListener('input', () => { primaryLimit = batchSize; showPrimary(); });
thread.addEventListener('change', () => { primaryLimit = batchSize; showPrimary(); });
let primaryLimit = batchSize, advancedLimit = batchSize;
let currentTab = 'graph', lastRun = '', shownPrimary = '', shownAdvanced = '', shownOptions = '';
let timer = null, lastRequest = 0, refreshing = false, rerender = false;
let snapshot = {rows:[]}, turns = [], withheldTurns = false;
let hookRows = [], hookLimit = batchSize, claudeNotice = '';
const expanded = new Set(), openBodies = new Set();
const rowKeys = new WeakMap();
const rowFingerprints = new WeakMap();

function mixedCodexSessions(entries) {
  const sessions = new Map();
  for (const entry of entries) {
    const p = entry?.conversation_preview;
    if (entry?.provider === 'codex' && (p?.is_root || p?.agent_path === '/root')
        && p.provider_native_id && ['provider_native','execweave_derived'].includes(p.thread_id_source)) {
      if (sessions.has(entry.source_id) && sessions.get(entry.source_id) !== p.provider_native_id) return true;
      sessions.set(entry.source_id, p.provider_native_id);
    }
  }
  return false;
}
const mixedCodexNotice = 'This recording contains multiple Codex sessions. Start a new recording to see messages from a single session.';

function agentTurns(graph, entries) {
  const agents = new Map(list(graph.nodes).filter(n => n?.type === 'agent').map(n => [n.id, n]));
  const allowed = new Set(['user_message','assistant_message','assistant_response']);
  const scopes = new Map(), recorded = new Map();
  for (const entry of entries) {
    const preview = entry?.conversation_preview, source = entry?.source_id;
    if (!agents.has(source) || !preview?.provider_native_id
        || !['provider_native','execweave_derived'].includes(preview.thread_id_source)) continue;
    if (!scopes.has(source)) scopes.set(source, new Set());
    scopes.get(source).add(JSON.stringify([entry.provider, preview.provider_native_id]));
  }
  for (const entry of entries) {
    const source = entry?.source_id, preview = entry?.conversation_preview;
    const agent = agents.get(source);
    if (!agent || scopes.get(source)?.size > 1) continue;
    // Framework model calls may contain application-generated prompts and
    // structured responses. Their role labels do not identify chat authors.
    if (agent.attributes?.framework) continue;
    const name = agent.name || source;
    for (const [position, message] of list(entry.dashboard_chat_messages ?? preview?.messages).entries()) {
      const candidate = entry.provider === 'cursor' &&
        ['user_prompt_candidate','assistant_response_candidate'].includes(message?.kind);
      if ((!candidate && !allowed.has(message?.kind)) || typeof message.text !== 'string' || !message.text
          || message.content_role === 'shared_injected_context'
          || message.content_state === 'provider_encrypted') continue;
      // Peer and parent/child routes are shown by the handoff projection, which
      // checks their participants and deduplicates matching delivery evidence.
      if (message.sender?.startsWith?.('/') && message.recipient?.startsWith?.('/')) continue;
      const user = message.kind === 'user_message' || message.kind === 'user_prompt_candidate';
      const at = typeof message.timestamp === 'string' ? message.timestamp : '';
      const key = JSON.stringify(['turn', entry.provider, source, preview?.thread_id,
        message.occurrence_id, message.ordinal ?? position, message.kind, at, message.text]);
      const thread = JSON.stringify([entry.provider, source, preview?.thread_id]);
      const ordinal = Number.isSafeInteger(message.ordinal) ? message.ordinal : position;
      recorded.set(key, {key, at, ...conversationTime(at), thread, ordinal, body:message.text,
        partial:message.dashboard_text_state === 'partial',
        qualification:candidate ? (user ? 'Prompt submission candidate' : 'Response candidate')
          : message.dashboard_hook_kind === 'claude.user_prompt' ? 'Prompt submitted'
          : message.dashboard_hook_kind === 'claude.assistant_final_response' ? 'Final response hook' : '',
        fromLabel:user ? 'User' : name, toLabel:user ? name : '', turn:true, role:user ? 'user' : 'assistant'});
    }
  }
  return {rows:[...recorded.values()], withheld:[...scopes.values()].some(ids => ids.size > 1)};
}

function describe(row) {
  if (row.bodyConflict) return 'Recorded sources contain differing bodies.';
  if (row.bodyState === 'opaque') return 'The provider exposed routing information without a readable body.';
  if (row.captured) return 'Body available from the recorded reference in Advanced.';
  return 'No readable body was included in this record.';
}

const avatarColors = ['--node-agent','--node-process','--node-file','--node-network','--node-tool','--node-model'];
function hashText(text) {
  let hash = 0;
  for (const char of String(text)) hash = (hash * 31 + char.codePointAt(0)) >>> 0;
  return hash;
}
// A label is the agent name, optionally followed by a bracketed alias that
// tells same-named agents apart. The alias stays visible but de-emphasized.
function splitLabel(label) {
  const match = /^(.*\S) \[([^\]]+)\]$/.exec(label || '');
  return match ? {name:match[1], alias:match[2]} : {name:label || '', alias:''};
}
// Show the shortest trailing part of an alias that still tells agents with
// the same name apart; the full alias stays available as a tooltip.
let aliasesByName = new Map(), aliasSignature = '';
function indexAliases(rows) {
  aliasesByName = new Map();
  for (const row of rows) for (const label of [row.fromLabel, row.toLabel]) {
    const {name, alias} = splitLabel(label);
    if (!alias) continue;
    if (!aliasesByName.has(name)) aliasesByName.set(name, new Set());
    aliasesByName.get(name).add(alias);
  }
  aliasSignature = JSON.stringify([...aliasesByName].map(([name, set]) => [name, [...set].sort()]));
}
function shortAlias(name, alias) {
  const parts = alias.split(/(?<=[:/])/);
  const others = [...(aliasesByName.get(name) || [])].filter(other => other !== alias);
  for (let take = 1; take < parts.length; take += 1) {
    const tail = parts.slice(-take).join('');
    if (others.every(other => !other.endsWith(tail))) return '…' + tail;
  }
  return alias;
}
function participant(label) {
  const {name, alias} = splitLabel(label);
  const span = make('span', name, 'who');
  if (alias) {
    const tag = make('span', shortAlias(name, alias), 'alias');
    tag.title = alias;
    span.append(' ', tag);
  }
  return span;
}
function initials(label) {
  const words = splitLabel(label).name.replace(/[^\p{L}\p{N} ]+/gu, ' ').trim().split(/\s+/).filter(Boolean);
  if (!words.length) return '?';
  return (words.length > 1 ? words[0][0] + words[1][0] : words[0][0]).toUpperCase();
}
function rowTone(row) {
  if (row.turn) return '';
  if (row.bodyConflict || row.state === 'failed') return 'danger';
  if (row.routingOnly || row.taskRecordOnly || row.unlinkedReceipt || row.state === 'missing' || row.state === 'unknown') return 'warn';
  return 'ok';
}
function needsAttention(row) {
  return !row.turn && (rowTone(row) === 'danger' || row.state === 'missing');
}

function card(row, showEvidence) {
  const item = make('article', '', 'transcript-row');
  rowKeys.set(item, row.key);
  item.dataset.messageKind = row.hook ? 'hook' : row.turn ? 'turn' : 'handoff';
  if (row.role) item.dataset.role = row.role;
  const speaker = row.role === 'user' ? 'User' : row.fromLabel;
  const avatar = make('span', row.hook ? '•' : initials(speaker), 'transcript-avatar');
  avatar.setAttribute('aria-hidden', 'true');
  if (row.role !== 'user' && !row.hook)
    avatar.style.setProperty('--avatar', 'var(' + avatarColors[hashText(splitLabel(speaker).name) % avatarColors.length] + ')');
  item.append(avatar);
  const meta = make('div', '', 'transcript-meta');
  const route = make('strong', '', 'transcript-route');
  route.append(participant(row.fromLabel));
  if (row.toLabel) route.append(make('span', ' → ', 'arrow'), participant(row.toLabel));
  meta.append(route);
  if (row.at) {
    const time = make('time', Number.isFinite(row.epoch) ? dateFormat.format(row.epoch) : row.at);
    time.dateTime = row.at; time.title = row.at; meta.append(time);
  }
  if (row.partial) meta.append(make('span', 'Partial text', 'transcript-state'));
  if (row.qualification) meta.append(make('span', row.qualification, 'transcript-state'));
  if (!row.turn) {
    const state = row.routingOnly ? 'Routing copy · authored link unverified'
      : row.taskRecordOnly ? 'Task record · dispatch link unverified'
      : row.unlinkedReceipt ? 'Receive record · send link unverified'
      : statuses[row.state];
    const pill = make('span', state, 'transcript-state');
    if (rowTone(row)) pill.dataset.tone = rowTone(row);
    meta.append(pill);
  }
  item.append(meta);
  if (row.body && (!row.routingOnly || showEvidence)) {
    const body = make('p', row.body, row.hook ? 'hook-body' : 'transcript-body');
    item.append(body);
    if (!row.hook) {
      const more = make('button', 'Show more', 'transcript-more');
      more.type = 'button'; more.hidden = true;
      more.addEventListener('click', () => {
        const open = item.classList.toggle('is-open');
        more.textContent = open ? 'Show less' : 'Show more';
        if (open) openBodies.add(row.key); else openBodies.delete(row.key);
      });
      if (openBodies.has(row.key)) { item.classList.add('is-open'); more.textContent = 'Show less'; }
      item.append(more);
    }
  }
  else if (!row.turn && !row.routingOnly) item.append(make('p', describe(row), 'transcript-note'));
  if (!showEvidence) return item;

  const details = make('details', '', 'transcript-evidence');
  details.append(make('summary', 'Evidence'),
    make('p', 'Sender ID · ' + row.from), make('p', 'Recipient ID · ' + row.to));
  if (row.returnEvent) details.append(make('p', 'Provider result event · ' + row.returnEvent));
  if (row.send) details.append(make('p', 'Send event · ' + row.send));
  if (row.receive) details.append(make('p', 'Receive event · ' + row.receive));
  if (row.failureReported && row.failure) details.append(make('p', 'Delivery failure event · ' + row.failure));
  for (const source of list(row.sources))
    details.append(make('p', [source.surface, 'record ' + source.ordinal, source.at, source.sha256].filter(Boolean).join(' · ')));
  for (const digest of list(row.bodyDigests)) details.append(make('p', 'Captured body SHA-256 · ' + digest));
  for (const variant of list(row.bodyVariants)) {
    if (variant.phase) details.append(make('p', 'Recorded ' + variant.phase + ' body'));
    details.append(make('p', variant.body, 'transcript-body'));
  }
  if (row.record) details.append(button('Open recorded event', () => {
    window.__execweaveInvestigation?.openRecord?.('messages', row.record);
  }));
  details.open = expanded.has(row.key);
  details.addEventListener('toggle', () => {
    if (!details.isConnected) return;
    if (details.open) expanded.add(row.key);
    else expanded.delete(row.key);
  });
  item.append(details);
  return item;
}

function renderCards(container, rows, showEvidence) {
  const existing = new Map([...container.children].map(item => [rowKeys.get(item), item]));
  const items = rows.map(row => {
    const fingerprint = JSON.stringify(row) + aliasSignature;
    const old = existing.get(row.key);
    if (old && rowFingerprints.get(old) === fingerprint) return old;
    const item = card(row, showEvidence);
    rowFingerprints.set(item, fingerprint);
    return item;
  });
  const visible = new Set(items);
  for (const old of existing.values()) if (!visible.has(old)) old.remove();
  let next = container.firstElementChild;
  for (const item of items) {
    if (item === next) next = next.nextElementSibling;
    else container.insertBefore(item, next);
  }
  // Consecutive messages on the same route read as one block in the transcript.
  rows.forEach((row, index) => {
    const previous = rows[index - 1];
    items[index].classList.toggle('is-continued', Boolean(!showEvidence && previous && !row.hook && !previous.hook
      && previous.fromLabel === row.fromLabel && previous.toLabel === row.toLabel && previous.role === row.role
      && previous.turn === row.turn && previous.thread === row.thread && previous.state === row.state
      && Number.isFinite(row.epoch) && Number.isFinite(previous.epoch) && row.epoch - previous.epoch < 5 * 60 * 1000));
  });
  measureBodies(items);
  return items;
}
function measureBodies(items) {
  // Resolve overflow when the rows become visible. Read all sizes before
  // toggling any controls so each row uses the same layout.
  const updates = [];
  for (const item of items) {
    const body = item.querySelector(':scope > .transcript-body'), more = item.querySelector(':scope > .transcript-more');
    if (!body || !more || !body.clientHeight) continue;
    const hidden = !item.classList.contains('is-open') && body.scrollHeight <= body.clientHeight + 2;
    if (more.hidden !== hidden) updates.push([more, hidden]);
  }
  for (const [more, hidden] of updates) more.hidden = hidden;
}

function showHooks() {
  hookDetails.hidden = !hookRows.length;
  const providers = new Set(hookRows.map(row => row.provider));
  const label = providers.size > 1 ? 'Provider' : providers.has('opencode') ? 'OpenCode' : 'Claude';
  hookSummary.textContent = label + ' hook observations (' + hookRows.length + ')';
  renderCards(hookList, hookDetails.open ? hookRows.slice(-hookLimit) : [], false);
  hookMore.hidden = hookRows.length <= hookLimit;
}

function observedHooks(entries) {
  const labels = {'claude.user_prompt':'Prompt submitted','claude.assistant_display_delta':'Displayed text',
    'claude.assistant_final_response':'Final response hook','opencode.completed_text':'OpenCode completed text'};
  const rows = new Map();
  for (const entry of entries) {
    if (!['claude','opencode'].includes(entry?.provider)) continue;
    for (const m of list(entry.dashboard_hook_observations)) {
      if (!Object.hasOwn(labels, m?.hook_kind) || !m.hook_kind.startsWith(entry.provider + '.')
          || typeof m.text !== 'string' || !m.text) continue;
      const session = typeof m.dashboard_hook_session === 'string' ? m.dashboard_hook_session : '';
      const at = m.timestamp || '', key = JSON.stringify([entry.source_id, session, m.hook_kind, m.ordinal, at, m.text]);
      rows.set(key, {key, at, ...conversationTime(at), ordinal:m.ordinal, thread:'', provider:entry.provider, fromLabel:labels[m.hook_kind],
        body:m.text, partial:m.dashboard_text_state === 'partial', qualification:session ? 'Session ' + session : '',
        turn:true, hook:true});
    }
  }
  return [...rows.values()].sort(compareConversationRows);
}

function threadOf(row) {
  if (row.pair) return {key:row.pair, label:[row.fromLabel, row.toLabel].sort().join(' ↔ ')};
  const agent = row.role === 'user' ? row.toLabel : row.fromLabel;
  return {key:JSON.stringify(['turn', row.thread]), label:'User ↔ ' + agent};
}
function updateThreads(rows) {
  const options = new Map();
  for (const row of rows) { const {key, label} = threadOf(row); if (!options.has(key)) options.set(key, label); }
  const signature = JSON.stringify([...options]);
  if (signature === thread.dataset.signature) return;
  thread.dataset.signature = signature;
  const picked = thread.value, all = make('option', 'All conversations');
  all.value = '';
  thread.replaceChildren(all, ...[...options].sort((a, b) => a[1].localeCompare(b[1])).map(([value, label]) => {
    const option = make('option', label); option.value = value; return option;
  }));
  thread.value = options.has(picked) ? picked : '';
  thread.hidden = options.size < 2;
}
function updateSummary(rows) {
  const people = new Set();
  for (const row of rows) for (const label of [row.fromLabel, row.toLabel]) if (label) people.add(label);
  const attention = rows.filter(needsAttention).length;
  summary.replaceChildren(rows.length + (rows.length === 1 ? ' message' : ' messages')
    + ' · ' + people.size + (people.size === 1 ? ' participant' : ' participants'));
  if (attention) summary.append(' · ', make('span', attention + ' need' + (attention === 1 ? 's' : '') + ' attention', 'attention'));
  summary.hidden = !rows.length;
  primaryTools.hidden = !rows.length;
}

function showPrimary() {
  const peerRowCount = snapshot.rows.filter(row => !row.routingOnly && !row.taskRecordOnly).length;
  const allRows = [...turns, ...snapshot.rows].sort(compareConversationRows);
  updateThreads(allRows);
  const query = search.value.trim().toLocaleLowerCase(), selected = thread.value;
  const rows = allRows.filter(row => (!selected || threadOf(row).key === selected)
    && (!query || [row.body, row.fromLabel, row.toLabel].some(text => String(text || '').toLocaleLowerCase().includes(query))));
  const signature = JSON.stringify([rows, primaryLimit, snapshot.finished, query, selected,
    snapshot.awaitingFinal, snapshot.scanComplete, withheldTurns, snapshot.mixedCodex, claudeNotice, hookRows.length]);
  if (signature === shownPrimary) return;
  shownPrimary = signature;
  updateSummary(allRows);
  indexAliases(allRows);
  noMatch.hidden = Boolean(rows.length || !allRows.length);
  primaryStatus.textContent = snapshot.awaitingFinal ? 'The final conversation snapshot is still syncing.'
    : !allRows.length && !snapshot.finished ? 'Waiting for recorded conversation messages.'
    : !snapshot.scanComplete ? 'Some communication records may be missing from this snapshot.'
    : !allRows.length ? 'No published chat messages or handoffs. Agent and model history is available in Advanced.'
    : !peerRowCount && turns.length && turns.every(row => row.role === 'user')
      ? (hookRows.length ? 'Prompt recorded. Additional observations appear below.'
        : 'Prompt recorded. No assistant reply is available in this snapshot.')
    : '';
  if (withheldTurns) {
    primaryStatus.textContent = [primaryStatus.textContent,
      'Published messages with conflicting agent identities were withheld.'].filter(Boolean).join(' ');
  }
  if (snapshot.mixedCodex) primaryStatus.textContent = mixedCodexNotice;
  if (claudeNotice) primaryStatus.textContent = [primaryStatus.textContent, claudeNotice].filter(Boolean).join(' ');
  renderCards(transcript, rows.slice(-primaryLimit), false);
  primaryMore.hidden = rows.length <= primaryLimit;
}

function showAdvanced() {
  const options = new Map(snapshot.rows.map(row => [row.pair, [row.fromLabel,row.toLabel].sort().join(' ↔ ')]));
  const previous = pair.value, all = make('option', 'All agent pairs');
  all.value = '';
  const selected = options.has(previous) ? previous : '';
  const rows = snapshot.rows.filter(row => !selected || row.pair === selected);
  const optionSignature = JSON.stringify([...options]);
  const signature = JSON.stringify([rows, optionSignature, selected, advancedLimit,
    snapshot.scanComplete, snapshot.awaitingFinal, snapshot.mixedCodex]);
  if (signature === shownAdvanced) return;
  shownAdvanced = signature;
  if (optionSignature !== shownOptions) {
    shownOptions = optionSignature;
    pair.replaceChildren(all, ...[...options].sort((a,b) => a[1].localeCompare(b[1])).map(([value,label]) => {
      const option = make('option', label); option.value = value; return option;
    }));
    pair.value = selected;
  }
  advancedStatus.textContent = snapshot.awaitingFinal ? 'The final conversation snapshot is still syncing.'
    : !snapshot.scanComplete ? 'Handoff evidence is partial in this snapshot.'
    : rows.length ? '' : 'No handoff evidence in this snapshot.';
  if (snapshot.mixedCodex) advancedStatus.textContent = mixedCodexNotice;
  const focused = document.activeElement;
  const focusedKey = evidence.contains(focused) ? rowKeys.get(focused.closest('article')) : undefined;
  const focusTarget = focused?.matches('button') ? 'button' : 'summary';
  for (const item of evidence.children) {
    const key = rowKeys.get(item);
    if (item.querySelector('details')?.open) expanded.add(key);
    else expanded.delete(key);
  }
  indexAliases(snapshot.rows);
  const cards = renderCards(evidence, rows.slice(-advancedLimit), true);
  if (focusedKey && focused !== document.activeElement) {
    const match = cards.find(item => rowKeys.get(item) === focusedKey);
    (match?.querySelector(focusTarget) || pair).focus({preventScroll:true});
  }
  advancedMore.hidden = rows.length <= advancedLimit;
}
pair.addEventListener('change', () => { advancedLimit = batchSize; showAdvanced(); });

function stage() {
  if (currentTab === 'graph') return;
  const graph = core.getGraph() || {};
  const agentPanel = window.__execweaveDashboard?.agentPanel;
  const entries = list(agentPanel?.getEntries?.() || window.__execweaveStaticConversations);
  const mixed = mixedCodexSessions(entries);
  const scoped = mixed ? entries.filter(entry => entry?.provider !== 'codex') : entries;
  snapshot = conversationSnapshot(graph, window.__execweaveInvestigation?.getIndex?.(), scoped,
    window.__execweaveStaticMode);
  if (mixed) {
    // Older shared Codex daemons may deliver unrelated hooks to the same run.
    // Distinct child IDs alone cannot bind their text to this invocation.
    const ids = new Set(entries.filter(entry => entry?.provider === 'codex').map(entry => entry.source_id));
    snapshot.rows = snapshot.rows.filter(row => !ids.has(row.from) && !ids.has(row.to));
    snapshot.mixedCodex = true;
  }
  if (snapshot.scope !== lastRun) {
    lastRun = snapshot.scope; primaryLimit = batchSize; advancedLimit = batchSize;
    hookLimit = batchSize; hookDetails.open = false;
    pair.value = ''; expanded.clear(); evidence.replaceChildren(); shownPrimary = ''; shownAdvanced = ''; shownOptions = '';
  }
  if (currentTab === 'conversations') {
    const published = agentTurns(graph, scoped);
    const states = new Set(scoped.filter(entry => entry?.provider === 'claude')
      .map(entry => entry.dashboard_transcript_state || (entry.dashboard_transcript_unverified ? 'failed' : '')));
    const unboundHooks = scoped.filter(entry => entry?.provider === 'claude'
      && entry.dashboard_transcript_state === 'unknown_hook_session').length;
    claudeNotice = [
      states.has('failed') && 'Some archived Claude content could not be verified.',
      states.has('viewer_limit') && 'Some Claude content exceeds the viewer read limit. The archive retains the original files.',
      states.has('partial_line') && 'The final line of a Claude transcript could not be parsed. Earlier complete turns are shown.',
      states.has('unknown_session') && 'Some Claude transcript records could not be assigned to a session.',
      states.has('ambiguous_hook_occurrence') && 'Conflicting Claude hook records share an event identifier. Their text could not be attributed.',
      unboundHooks && (unboundHooks + ' Claude hook ' + (unboundHooks === 1 ? 'record has' : 'records have')
        + ' no confirmed session.'),
      states.has('verified_empty') && !published.rows.length && 'No authored Claude turns were found in the verified transcript.',
    ].filter(Boolean).join(' ');
    hookRows = observedHooks(scoped); showHooks();
    turns = published.rows; withheldTurns = published.withheld; showPrimary();
  } else showAdvanced();
}

function refresh() {
  stage();
  if (window.__execweaveStaticMode || currentTab === 'graph' || timer) return;
  if (refreshing) { rerender = true; return; }
  const since = Date.now() - lastRequest;
  if (since < 1500) {
    timer = window.setTimeout(() => { timer = null; refresh(); }, 1500 - since);
    return;
  }
  lastRequest = Date.now(); refreshing = true;
  Promise.resolve(window.__execweaveDashboard?.agentPanel?.refresh?.({includeInvestigation:true}))
    .catch(() => {}).finally(() => {
      refreshing = false; stage();
      if (rerender) { rerender = false; refresh(); }
    });
}
window.addEventListener('execweave:dashboard-tab', event => {
  currentTab = event.detail.tab;
  refresh();
  if (currentTab === 'conversations') measureBodies([...transcript.children]);
});
window.addEventListener('execweave:conversation-sync', stage);
const previous = window.__execweaveDashboard || {};
window.__execweaveDashboard = {
  ...previous,
  onPayload(data) { previous.onPayload?.(data); if (data?.kind !== 'noop') refresh(); },
  onFinished(...args) { previous.onFinished?.(...args); refresh(); },
};
})();
""".replace("/* CONVERSATION_ROWS */", CONVERSATION_ROWS_JS)


def inject_conversation_reader(html: str) -> str:
    ui = f'<style id="execweave-conversation-tab-style">{_STYLE}</style><script>{_SCRIPT}</script>'
    return html.replace("</body>", ui + "\n</body>", 1)
