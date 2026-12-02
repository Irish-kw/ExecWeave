"""Project existing archived handoff evidence for Dashboard display."""

CONVERSATION_ROWS_JS = r"""
const list = value => Array.isArray(value) ? value : [];

function conversationTime(at) {
  const hasZone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(at);
  const epoch = hasZone ? Date.parse(at) : NaN;
  if (!Number.isFinite(epoch)) return {epoch:Infinity, fraction:''};
  const fraction = at.match(/\.\d{3}(\d+)(?:Z|[+-]\d{2}:?\d{2})$/i)?.[1] || '';
  return {epoch, fraction:fraction.replace(/0+$/, '')};
}

function compareConversationRows(a, b) {
  if (a.epoch !== b.epoch) return a.epoch - b.epoch;
  if (a.fraction !== b.fraction) return a.fraction < b.fraction ? -1 : 1;
  if (a.turn !== b.turn) return a.turn ? -1 : 1;
  if (a.turn && b.turn) {
    const byThread = a.thread.localeCompare(b.thread);
    if (byThread) return byThread;
    if (a.ordinal !== b.ordinal) return a.ordinal - b.ordinal;
  }
  return a.key.localeCompare(b.key);
}

function replySources(message, source) {
  const observations = Array.isArray(message.evidence_observations) ? message.evidence_observations : [];
  const distinct = new Map();
  for (const item of observations) {
    if (!item || !['owner_provider_transcript','parent_routing_transcript','hook_supplied_content'].includes(item.surface)
        || typeof item.sha256 !== 'string' || !/^[a-f0-9]{64}$/.test(item.sha256)
        || typeof item.timestamp !== 'string' || !item.timestamp
        || !Number.isSafeInteger(item.ordinal) || item.ordinal < 0) continue;
    const observation = {surface:item.surface, sha256:item.sha256, at:item.timestamp, ordinal:item.ordinal,
      owner:typeof item.source_id === 'string' ? item.source_id : source};
    distinct.set(JSON.stringify(observation), observation);
  }
  return [...distinct.values()];
}

function primaryTranscript(sources) {
  const surface = sources.some(item => item.surface === 'owner_provider_transcript')
    ? 'owner_provider_transcript' : 'parent_routing_transcript';
  return sources.filter(item => item.surface === surface);
}

function distinctCodexPreviews(candidates) {
  const parents = candidates.map((_, index) => index), observations = new Map();
  function root(index) {
    while (parents[index] !== index) {
      parents[index] = parents[parents[index]];
      index = parents[index];
    }
    return index;
  }
  for (const [index, candidate] of candidates.entries()) {
    const {provider, source, from, to, message, body, opaque, sources} = candidate;
    if (provider !== 'codex') continue;
    for (const item of primaryTranscript(sources)) {
      const key = JSON.stringify([source, from, to, message.kind, opaque ? null : body,
        item.sha256, item.ordinal, item.at]);
      if (!observations.has(key)) observations.set(key, index);
      else parents[root(index)] = root(observations.get(key));
    }
  }
  const components = new Map();
  for (const [index, candidate] of candidates.entries()) {
    const group = root(index);
    if (!components.has(group)) components.set(group, []);
    components.get(group).push(candidate);
  }
  const distinct = [];
  for (const members of components.values()) {
    const occurrences = new Set(members.map(item => item.message.occurrence_id).filter(Boolean));
    const messageIds = new Set(members.map(item => item.message.message_id).filter(Boolean));
    if (members.length === 1 || occurrences.size > 1 || messageIds.size > 1) {
      distinct.push(...members);
      continue;
    }
    const keeper = members.reduce((first, item) => item.key < first.key ? item : first);
    for (const item of members) {
      if (item === keeper) continue;
      keeper.sources.push(...item.sources);
      keeper.aliases.push(item.key, ...item.aliases);
      keeper.phases = [...new Set([...keeper.phases, ...item.phases])];
    }
    if (keeper.phases.includes('received')) keeper.receiptObserved = true;
    distinct.push(keeper);
  }
  return distinct;
}

function codexMirrorKeys(candidate, channel, surface) {
  return candidate.sources.filter(item => item.surface === surface)
    .map(item => codexMirrorKey(candidate, channel, item));
}

function codexMirrorKey(candidate, channel, item) {
  return JSON.stringify([channel, candidate.from, candidate.to, item.sha256, item.ordinal, item.at]);
}

function codexRoutingCopies(candidates) {
  const records = new Map(), copies = new Set();
  for (const candidate of candidates) {
    if (candidate.provider !== 'codex' || candidate.message.kind !== 'final_answer'
        || candidate.source !== candidate.to) continue;
    for (const key of codexMirrorKeys(candidate, 'routing', 'owner_provider_transcript')) {
      if (!records.has(key)) records.set(key, candidate);
      else if (records.get(key) !== candidate) records.set(key, null);
    }
  }
  for (const candidate of candidates) {
    if (candidate.provider !== 'codex' || candidate.message.kind !== 'final_answer'
        || candidate.source !== candidate.from) continue;
    const matches = new Set(codexMirrorKeys(candidate, 'routing', 'parent_routing_transcript')
      .filter(key => records.has(key)).map(key => records.get(key)));
    if (matches.size !== 1) continue;
    const record = matches.values().next().value;
    if (!record || record.body !== candidate.body || record.opaque !== candidate.opaque) continue;
    record.aliases.push(candidate.key, ...candidate.aliases);
    record.sources.push(...candidate.sources.map(item => item.surface === 'parent_routing_transcript'
      && records.get(codexMirrorKey(candidate, 'routing', item)) === record
      ? {...item, surface:'owner_provider_transcript', owner:record.source} : item));
    record.phases = [...new Set([...record.phases, ...candidate.phases])];
    if (candidate.receiptObserved || candidate.message.phase === 'received') record.receiptObserved = true;
    copies.add(candidate);
  }
  return copies;
}

function codexTranscriptMirrors(candidates) {
  const claims = new Map(), suppressed = new Set();
  const assignment = candidate => candidate.message.kind === 'task'
    && candidate.phases.includes('assignment');
  for (const candidate of candidates) {
    if (candidate.provider !== 'codex' || candidate.source !== candidate.from) continue;
    const isAssignment = assignment(candidate);
    const isReply = candidate.message.kind === 'subagent_final_response'
      && candidate.phases.includes('final_answer') && candidate.body && !candidate.opaque
      && candidate.sources.some(item => item.surface === 'owner_provider_transcript');
    if (!isAssignment && !isReply) continue;
    const keys = isAssignment ? codexMirrorKeys(candidate, 'assignment', 'owner_provider_transcript')
      : codexMirrorKeys(candidate, 'reply', 'parent_routing_transcript');
    for (const key of keys) {
      const owners = claims.get(key) || new Map();
      owners.set(candidate.key, candidate);
      claims.set(key, owners);
    }
  }
  for (const candidate of candidates) {
    if (candidate.provider !== 'codex' || candidate.source !== candidate.to) continue;
    const isAssignment = assignment(candidate) || candidate.message.kind === 'new_task';
    const isReply = candidate.message.kind === 'final_answer' && candidate.body && !candidate.opaque;
    if (!isAssignment && !isReply) continue;
    const keys = isAssignment ? codexMirrorKeys(candidate, 'assignment', 'parent_routing_transcript')
      : codexMirrorKeys(candidate, 'reply', 'owner_provider_transcript');
    const owners = new Set();
    let ambiguous = false;
    for (const key of keys) {
      const options = claims.get(key);
      if (!options) continue;
      if (options.size !== 1) { ambiguous = true; break; }
      for (const owner of options.values()) {
        if (owner.opaque !== candidate.opaque || (!owner.opaque && owner.body !== candidate.body)) {
          ambiguous = true; break;
        }
        owners.add(owner);
      }
    }
    // Both sides must identify the same immutable parent transcript record.
    // An opaque body, repeated text or nearby time supplies no identity.
    if (!ambiguous && owners.size === 1) {
      const owner = owners.values().next().value;
      owner.aliases.push(candidate.key, ...candidate.aliases);
      const mirrorSurface = isAssignment ? 'parent_routing_transcript' : 'owner_provider_transcript';
      const ownerSurface = isAssignment ? 'owner_provider_transcript' : 'parent_routing_transcript';
      const channel = isAssignment ? 'assignment' : 'reply';
      const matchedRecords = new Set(candidate.sources.filter(item => item.surface === mirrorSurface
        && claims.get(codexMirrorKey(candidate, channel, item))?.has(owner.key))
        .map(item => JSON.stringify([item.ordinal, item.at])));
      owner.sources.push(...candidate.sources.map(item => item.surface === mirrorSurface
        && matchedRecords.has(JSON.stringify([item.ordinal, item.at]))
        ? {...item, surface:ownerSurface} : item));
      if (candidate.message.phase === 'received' || candidate.receiptObserved) owner.receiptObserved = true;
      suppressed.add(candidate);
    }
  }
  return suppressed;
}

function conversationSnapshot(graph, index, entries, isStatic) {
  const string = value => typeof value === 'string' ? value : '';
  const scope = JSON.stringify([graph.session_id || '', graph.source_path || '']);
  const accepted = index?.scope === 'recorded_event_investigation'
    && JSON.stringify([index.session_id || '', index.source_path || '']) === scope;
  const agents = new Map(), paths = new Map(), knownNonAgents = new Set();
  for (const node of list(graph.nodes)) {
    const id = string(node?.id);
    if (!id) continue;
    const native = !node.inferred && !node.viewer_only
      && !node.attributes?.inferred && !node.attributes?.viewer_only;
    if (agents.has(id)) { agents.set(id, null); knownNonAgents.delete(id); }
    else if (node.type === 'agent' && native) agents.set(id, node);
    else {
      agents.set(id, null);
      if (node.type && node.type !== 'agent' && native) knownNonAgents.add(id);
    }
  }
  for (const [id, node] of agents) {
    if (!node) continue;
    for (const path of new Set([node.attributes?.agent_path, node.attributes?.child_agent_path,
                                node.attributes?.root_agent_path])) {
      if (typeof path !== 'string' || !path) continue;
      paths.set(path, paths.has(path) ? null : id);
    }
  }
  const agentId = value => {
    if (typeof value !== 'string') return null;
    return agents.has(value) ? (agents.get(value) ? value : null) : paths.get(value);
  };
  const nameCounts = new Map(), agentAliases = new Map();
  for (const entry of list(entries)) {
    const id = entry?.source_id, path = entry?.conversation_preview?.agent_path;
    if (!agents.get(id) || typeof path !== 'string' || !path || path === '/root') continue;
    if (agentAliases.has(id) && agentAliases.get(id) !== path) agentAliases.set(id, null);
    else agentAliases.set(id, path);
  }
  const agentName = id => string(agents.get(id)?.name) || id;
  const shortAlias = (id, path) => /^\/root\/[a-f0-9]{12,}$/i.test(path || '')
    ? agentName(id) + ' [' + path.slice(-6) + ']' : path;
  const pathCounts = new Map();
  for (const [id, path] of agentAliases) {
    const alias = shortAlias(id, path);
    pathCounts.set(alias, (pathCounts.get(alias) || 0) + 1);
  }
  for (const [id, node] of agents) {
    if (node) nameCounts.set(agentName(id), (nameCounts.get(agentName(id)) || 0) + 1);
  }
  const label = id => {
    if (nameCounts.get(agentName(id)) === 1) return agentName(id);
    const path = shortAlias(id, agentAliases.get(id));
    if (path && pathCounts.get(path) === 1) return path;
    return agentName(id) + ' [' + id + ']';
  };
  const rows = new Map(), routes = new Map(), unbound = new Set(), previewTargets = new Map();
  const results = new Map(), unlinkedResults = new Set(), indexedRoutes = new Map();
  const delivery = graph.observation_assessment?.message_delivery || {};
  const legacyDeliveryRollup = delivery.basis === 'explicit_message_sent_and_received_events';
  let hasConflictingSend = false;
  const routeKey = (emitter, id, from, to) => JSON.stringify([emitter, id, from, to]);
  const gapKey = (emitter, id, from, to, eventId) =>
    JSON.stringify(['unconfirmed send', emitter || null, id, from, to, eventId || null]);
  const remember = (key, row) => {
    if (rows.has(key)) return;
    rows.set(key, {...row, key, fromLabel: label(row.from), toLabel: label(row.to),
      pair: JSON.stringify([row.from, row.to].sort())});
  };
  if (accepted) {
    const keyCounts = new Map();
    for (const item of list(index.messages)) keyCounts.set(item?.key, (keyCounts.get(item?.key) || 0) + 1);
    for (const item of list(index.messages)) {
      if (knownNonAgents.has(item?.owner_id) || knownNonAgents.has(item?.target_id)) continue;
      if (!item?.key || keyCounts.get(item.key) !== 1 || item.identity_bound !== true
          || !agents.get(item.owner_id) || !agents.get(item.target_id)
          || item.owner_id === item.target_id) {
        if (agents.get(item?.owner_id) || agents.get(item?.target_id)) unbound.add(item?.key || item);
        continue;
      }
      const phases = list(item.phases), observations = list(item.observations);
      const send = observations.find(o => o.phase === 'sent'), receive = observations.find(o => o.phase === 'received');
      const sendIds = observations.filter(o => o.phase === 'sent' && o.event_id).map(o => o.event_id);
      const aliases = item.native_id ? [...new Set(sendIds)].flatMap(id =>
        [gapKey(item.framework, item.native_id, item.owner_id, item.target_id, id),
         gapKey(null, item.native_id, item.owner_id, item.target_id, id)]) : [];
      remember(item.key, {from: item.owner_id, to: item.target_id, at: string(send?.timestamp || receive?.timestamp),
        send: send?.event_id || null, receive: receive?.event_id || null, sendIds,
        state: phases.includes('received') ? 'received'
          : phases.includes('sent') && item.native_id ? 'missing' : 'unknown',
        body: '', captured: list(item.references).some(x => x.state === 'registered_not_read'),
        bodyState: list(item.references).length && list(item.references).every(x => x.state === 'not_recorded') ? 'not_captured' : 'unknown',
        record: item.key, nativeId:item.native_id, source: null, framework: item.framework, aliases});
      for (const reference of list(item.references)) {
        if (reference.state !== 'registered_not_read' || !reference.reference?.sha256) continue;
        const slot = JSON.stringify([item.framework, item.native_id, reference.phase]);
        if (!previewTargets.has(slot)) previewTargets.set(slot, []);
        previewTargets.get(slot).push({rowKey:item.key, sha256:reference.reference.sha256});
      }
      const unscoped = routeKey(null, item.native_id, item.owner_id, item.target_id);
      const matching = indexedRoutes.get(unscoped) || [];
      matching.push(item.key); indexedRoutes.set(unscoped, matching);
      const key = routeKey(item.framework, item.native_id, item.owner_id, item.target_id);
      routes.set(key, routes.has(key) ? null : item.key);
    }
    if (legacyDeliveryRollup) {
      for (const matching of indexedRoutes.values()) {
        if (matching.length !== 1) continue;
        const row = rows.get(matching[0]);
        if (row.nativeId) row.aliases.push(gapKey(null, row.nativeId, row.from, row.to, null));
      }
    }
    for (const key of routes.values()) {
      const row = rows.get(key);
      if (row?.nativeId) row.aliases.push(gapKey(row.framework, row.nativeId, row.from, row.to, null));
    }
  }
  const recordClaudeResult = (source, target, at, eventId) => {
    if (!eventId || !agents.get(source) || !agents.get(target) || source === target) return;
    const key = JSON.stringify(['claude result', eventId, source, target]);
    remember(key, {from:source, to:target, at:string(at), send:null, receive:null,
      returnEvent:eventId, state:'returned', body:'', captured:false, source});
    if (typeof at !== 'string' || !at || !Number.isFinite(Date.parse(at))) return;
    const slot = JSON.stringify([source, at]);
    if (!results.has(slot)) results.set(slot, key);
    else if (results.get(slot) !== key) results.set(slot, null);
  };
  // Display the hook events already present in the existing graph.
  // A multi-event edge cannot prove the identity or time of each return.
  for (const edge of list(graph.edges)) {
    if (edge?.relation === 'RETURNED_AGENT_RESULT' && edge.count === 1 && !edge.inferred
        && list(edge.event_types).includes('semantic.claude.subagent.result_returned')
        && list(edge.attributions).includes('claude_hook') && list(edge.event_ids).length === 1)
      recordClaudeResult(edge.source, edge.target, edge.first_seen, edge.event_ids[0]);
  }
  const gapRoutes = new Map();
  for (const gap of list(delivery.unconfirmed)) {
    const {message_id: id, sender_id: from, recipient_id: to} = gap || {};
    if (!id || !agents.get(from) || !agents.get(to) || from === to) continue;
    const failed = gap.delivery_failure_proven === true;
    const markFailed = row => {
      row.failureReported = true;
      row.failure = string(gap.failure_event_id);
      if (row.state !== 'received') row.state = 'failed';
    };
    const emitter = string(gap.framework);
    const route = routeKey(emitter || null, id, from, to);
    const key = gapKey(emitter, id, from, to, gap.send_event_id);
    const indexed = emitter && rows.get(routes.get(route));
    const sends = indexed?.sendIds || (indexed?.send ? [indexed.send] : []);
    if (indexed && (!gap.send_event_id || sends.includes(gap.send_event_id))) {
      if (failed) markFailed(indexed);
      continue;
    }
    let conflicting = Boolean(emitter && routes.has(route));
    const alternatives = indexedRoutes.get(routeKey(null, id, from, to)) || [];
    if (!emitter && alternatives.length) {
      const matches = alternatives.filter(value => gap.send_event_id && rows.get(value)?.sendIds.includes(gap.send_event_id));
      if (matches.length === 1) {
        if (failed) markFailed(rows.get(matches[0]));
        continue;
      }
      // The built-in rollup has no independent event ID. Improve its
      // route with a unique scoped observation from the same recording.
      if (legacyDeliveryRollup && !gap.send_event_id && !failed && alternatives.length === 1) continue;
      conflicting = true;
    }
    if (conflicting) hasConflictingSend = true;
    remember(key, {from, to, at: string(gap.timestamp), send: gap.send_event_id || null,
      receive: null, state: 'missing', body: '', captured: false, bodyState: 'unknown',
      record: null, source: from, framework: emitter, unmatchedSend:conflicting});
    if (failed) markFailed(rows.get(key));
    if (!gapRoutes.has(route)) gapRoutes.set(route, new Set());
    gapRoutes.get(route).add(key);
  }
  for (const [route, keys] of gapRoutes) {
    routes.set(route, !routes.has(route) && keys.size === 1 ? keys.values().next().value : null);
  }
  const native = [];
  for (const entry of list(entries)) {
    const source = string(entry?.source_id);
    if (!agents.get(source)) continue;
    for (const message of list(entry.conversation_preview?.messages)) {
      if (!message || message.content_role === 'shared_injected_context') continue;
      const sender = string(message.sender), recipient = string(message.recipient);
      const id = string(message.message_id), at = string(message.timestamp);
      const occurrence = string(message.occurrence_id);
      const body = string(message.text);
      const opaque = message.content_state === 'provider_encrypted';
      const digest = string(message.content_reference_sha256);
      if (entry.provider === 'claude' && message.kind === 'subagent_final_response') {
        const result = rows.get(results.get(JSON.stringify([source, at])));
        const targetMatches = result && (!recipient || agentId(recipient) === result.to);
        if (targetMatches && body && !opaque) {
          if (!result.body) { result.body = body; result.bodyDigests = digest ? [digest] : []; }
          else if (result.body !== body || result.bodyConflict) {
            if (!result.bodyVariants) result.bodyVariants = [{
              body:result.body, at, sources:[], digests:[...result.bodyDigests]
            }];
            const variant = result.bodyVariants.find(item => item.body === body);
            if (!variant) result.bodyVariants.push({body, at, sources:[], digests:digest ? [digest] : []});
            else if (digest) {
              variant.digests ||= [];
              if (!variant.digests.includes(digest)) variant.digests.push(digest);
            }
            result.bodyConflict = true;
          } else if (digest && !result.bodyDigests.includes(digest)) result.bodyDigests.push(digest);
        } else if (!targetMatches) unlinkedResults.add(JSON.stringify([source, recipient, at, digest, message.kind]));
        continue;
      }
      if (message.kind !== 'agent_message' && !(sender.startsWith('/') && recipient.startsWith('/'))) continue;
      const from = agentId(sender), to = agentId(recipient);
      const typedSlot = JSON.stringify([entry.provider, id, message.phase]);
      if (id && previewTargets.has(typedSlot)) {
        const matching = new Set(previewTargets.get(typedSlot)
          .filter(reference => !digest || digest === reference.sha256)
          .map(reference => rows.get(reference.rowKey))
          .filter(row => (source === row.from || source === row.to)
            && (from ? from === row.from : sender === agentName(row.from))
            && (to ? to === row.to : recipient === agentName(row.to))));
        if (matching.size === 1) {
          const indexed = matching.values().next().value;
          if (body && !opaque) {
            // Match already captured previews by emitter, occurrence, phase,
            // and participants. This binds display text, not content integrity.
            indexed.previewBodies ||= new Map();
            const phase = message.phase, seen = indexed.previewBodies.get(phase) || new Set();
            seen.add(body); indexed.previewBodies.set(phase, seen);
            const bodies = new Set([...indexed.previewBodies.values()].flatMap(values => [...values]));
            indexed.body = bodies.size === 1 ? bodies.values().next().value : '';
            indexed.bodyConflict = bodies.size > 1;
            if (indexed.bodyConflict) {
              indexed.bodyVariants = [...indexed.previewBodies].flatMap(([phase, values]) =>
                [...values].map(body => ({phase, body})));
            }
          }
          const alias = routeKey(entry.provider, id, indexed.from, indexed.to);
          if (!indexed.aliases.includes(alias)) indexed.aliases.push(alias);
          continue;
        }
      }
      if (!from || !to || from === to || (source !== from && source !== to)) {
        if (message.kind === 'agent_message' || (sender.startsWith('/') && recipient.startsWith('/')))
          unbound.add(JSON.stringify([sender, recipient, id || occurrence || at, message.kind]));
        continue;
      }
      const sources = replySources(message, source);
      const fallback = JSON.stringify([entry.provider, source, from, to, id || null, occurrence || at,
        message.ordinal ?? null, message.phase || '', body]);
      const primary = entry.provider === 'codex' ? primaryTranscript(sources)
        .map(item => JSON.stringify([item.sha256, item.ordinal, item.at])).sort() : [];
      // A Codex preview ID by itself does not establish a common
      // occurrence between the author's record and a routing copy.
      const route = id && entry.provider !== 'codex' ? routeKey(entry.provider, id, from, to) : null;
      const key = route && !routes.has(route) ? route
        : primary.length ? JSON.stringify([fallback, primary]) : fallback;
      const aliases = key !== fallback && !route ? [fallback, ...primary.map(record =>
        JSON.stringify(['transcript observation', source, from, to, message.kind, record]))] : [];
      native.push({provider:entry.provider, message, source, from, to, at, route, key, body, opaque,
        aliases, phases:[message.phase], sources});
    }
  }
  const observations = distinctCodexPreviews(native);
  const routingCopies = codexRoutingCopies(observations);
  const distinct = observations.filter(candidate => !routingCopies.has(candidate));
  const mirrors = codexTranscriptMirrors(distinct);
  for (const candidate of distinct) {
    if (mirrors.has(candidate)) continue;
    const {message, source, from, to, at, route, key, body, opaque, sources, aliases} = candidate;
    const joined = route ? routes.get(route) : null;
    const previous = rows.get(joined || key);
    const uniqueSources = items => [...new Map(items.map(item => [JSON.stringify(item), item])).values()];
    if (previous) {
      if (!previous.record && body && !opaque) {
        if (!previous.body) previous.body = body;
        else if (previous.body !== body || previous.bodyVariants) {
          if (!previous.bodyVariants) previous.bodyVariants = [{
            body:previous.body, at:previous.at, sources:list(previous.sources)
          }];
          if (!previous.bodyVariants.some(variant => variant.body === body && variant.at === at))
            previous.bodyVariants.push({body, at, sources});
          previous.bodyConflict = true;
        }
      }
      if (!previous.at) previous.at = at;
      if (!previous.source) previous.source = source;
      if (!previous.record && (message.phase === 'received' || candidate.receiptObserved)) previous.state = 'received';
      if (sources.length) previous.sources = uniqueSources([...list(previous.sources), ...sources]);
      if (aliases.length) previous.aliases = [...new Set([...list(previous.aliases), ...aliases])];
      continue;
    }
    // Codex's routed FINAL_ANSWER envelope can arrive before the index attaches
    // its transcript reference. Reserve the main feed body for the authored reply.
    const routingOnly = candidate.provider === 'codex' && message.kind === 'final_answer';
    const taskRecordOnly = candidate.provider === 'codex' && source === to
      && (message.kind === 'new_task' || message.kind === 'task');
    const unlinkedReceipt = route && routes.get(route) === null && message.phase === 'received';
    remember(key, {from, to, at, send: null, receive: null, record: null, source, sources:uniqueSources(sources),
      aliases, routingOnly, taskRecordOnly, unlinkedReceipt,
      state: message.phase === 'received' || candidate.receiptObserved ? 'received' : 'unknown',
      captured: false, body: opaque ? '' : body, bodyState: opaque ? 'opaque' : 'unknown'});
  }
  const ordered = [...rows.values()].map(row => ({...row, ...conversationTime(row.at)})).sort(compareConversationRows);
  for (const row of ordered) {
    if (row.bodyConflict) { row.body = ''; row.bodyDigests = []; }
  }
  const inspection = accepted ? index.inspection || {} : {};
  const finished = isStatic || document.getElementById('status')?.classList.contains('finished');
  const sync = window.__execweaveDashboard?.agentPanel?.getSynchronizationStatus?.()?.state;
  const awaitingFinal = finished && !isStatic && sync !== 'synced';
  const scanComplete = accepted && inspection.state === 'scanned_selected_streams' && !inspection.graph_inventory_partial
    && !inspection.limit_reached && !inspection.scope_rejected && !inspection.invalid_records
    && !inspection.conflicting_event_ids
    && !awaitingFinal && !list(entries).some(entry => entry?.conversation_preview?.messages_truncated);
  const coverageKnown = scanComplete && ordered.some(row => row.record && (row.send || row.receive))
    && !ordered.some(row => row.state === 'unknown' || row.state === 'returned' || row.unlinkedReceipt)
    && !unbound.size && !unlinkedResults.size && !hasConflictingSend;
  const last = [...ordered].reverse().find(row => Number.isFinite(row.epoch));
  const origin = isStatic ? 'Saved run' : finished ? 'Live capture finished' : 'Live capture';
  return {scope, rows: ordered, coverageKnown, scanComplete, indexAvailable:accepted,
    unbound: unbound.size, unlinkedResults:unlinkedResults.size, finished, awaitingFinal,
    origin, latest: last ? {timestamp:last.at, epoch:last.epoch} : null};
}
"""
