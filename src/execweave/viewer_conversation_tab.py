"""A run transcript and its evidence in the existing Dashboard shell."""

from .viewer_conversation_rows import CONVERSATION_ROWS_JS


_STYLE = """
#execweave-agent-conversations .run-transcript,
#execweave-advanced-conversations .run-transcript{max-width:980px;margin:0 auto}
.run-transcript h1,.run-transcript h2{margin:0 0 12px;font-size:18px}
.run-transcript .transcript-note{font-size:12px;color:var(--muted);margin:8px 0 12px}
.run-transcript .transcript-note:empty{display:none}
.run-transcript .transcript-row{padding:12px 14px;border-bottom:1px solid var(--border);overflow-wrap:anywhere}
.run-transcript .transcript-row:last-child{border-bottom:0}
.run-transcript .transcript-list:not(:empty){background:var(--panel);border:1px solid var(--border);border-radius:9px;margin-bottom:12px}
.run-transcript .transcript-meta{display:flex;align-items:baseline;flex-wrap:wrap;gap:5px 12px}
.run-transcript .transcript-state,.run-transcript time{color:var(--muted);font-size:12px}
.run-transcript .transcript-body,.run-transcript .hook-body{margin:6px 0 0;white-space:pre-wrap;font-size:14px;line-height:1.55}
.run-transcript .transcript-control{font:inherit;padding:5px 9px;border:1px solid var(--border);border-radius:6px;background:var(--panel2);color:var(--text)}
.run-transcript button,.run-transcript summary{cursor:pointer}
.run-transcript .transcript-tools{display:flex;gap:8px 12px;align-items:center;flex-wrap:wrap}
.run-transcript .transcript-evidence{margin:9px 0 0;color:var(--muted);font-size:12px}
.run-transcript .transcript-evidence p,.run-transcript .transcript-evidence ul{margin:6px 0}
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
primaryView.append(make('h1','Agent conversations'), primaryStatus, transcript, primaryMore, hookDetails);
advancedView.append(make('h2','Handoff evidence'), tools, advancedStatus, evidence, advancedMore);
primary.append(primaryView); advanced.append(advancedView);
let primaryLimit = batchSize, advancedLimit = batchSize;
let currentTab = 'graph', lastRun = '', shownPrimary = '', shownAdvanced = '', shownOptions = '';
let timer = null, lastRequest = 0, refreshing = false, rerender = false;
let snapshot = {rows:[]}, turns = [], withheldTurns = false;
let hookRows = [], hookLimit = batchSize, claudeNotice = '';
const expanded = new Set();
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

function card(row, showEvidence) {
  const item = make('article', '', 'transcript-row');
  rowKeys.set(item, row.key);
  item.dataset.messageKind = row.hook ? 'hook' : row.turn ? 'turn' : 'handoff';
  const meta = make('div', '', 'transcript-meta');
  meta.append(make('strong', [row.fromLabel,row.toLabel].filter(Boolean).join(' → ')));
  if (row.partial) meta.append(make('span', 'Partial text', 'transcript-state'));
  if (row.qualification) meta.append(make('span', row.qualification, 'transcript-state'));
  if (row.at) {
    const time = make('time', Number.isFinite(row.epoch) ? dateFormat.format(row.epoch) : row.at);
    time.dateTime = row.at; time.title = row.at; meta.append(time);
  }
  if (!row.turn) {
    const state = row.routingOnly ? 'Routing copy · authored link unverified'
      : row.taskRecordOnly ? 'Task record · dispatch link unverified'
      : row.unlinkedReceipt ? 'Receive record · send link unverified'
      : statuses[row.state];
    meta.append(make('span', state, 'transcript-state'));
  }
  item.append(meta);
  if (row.body && (!row.routingOnly || showEvidence)) item.append(make('p', row.body, row.hook ? 'hook-body' : 'transcript-body'));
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
    const fingerprint = JSON.stringify(row);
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
  return items;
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

function showPrimary() {
  const peerRowCount = snapshot.rows.filter(row => !row.routingOnly && !row.taskRecordOnly).length;
  const rows = [...turns, ...snapshot.rows].sort(compareConversationRows);
  const signature = JSON.stringify([rows, primaryLimit, snapshot.finished,
    snapshot.awaitingFinal, snapshot.scanComplete, withheldTurns, snapshot.mixedCodex, claudeNotice, hookRows.length]);
  if (signature === shownPrimary) return;
  shownPrimary = signature;
  primaryStatus.textContent = snapshot.awaitingFinal ? 'The final conversation snapshot is still syncing.'
    : !rows.length && !snapshot.finished ? 'Waiting for recorded conversation messages.'
    : !snapshot.scanComplete ? 'Some communication records may be missing from this snapshot.'
    : !rows.length ? 'No published chat messages or handoffs. Agent and model history is available in Advanced.'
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
