"""Display registered OpenCode text parts that precede the completed-text hook."""

from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from .content_integrity import ArchiveReadError, _constant, _read, _unique_keys
from .conversation_preview_common import _agent_identity
from .viewer_content_inspector import viewer_content_reference


def _text(value):
    return isinstance(value, str) and bool(value)


def _attributes(node):
    attrs = node.get("attributes")
    return attrs if isinstance(attrs, dict) else {}


def _provider_event(root, ref):
    size = ref["size_bytes"]
    try:
        mark, data = _read(root, ref["safe_relative_path"], size, collect=True)
        if mark == {"size_bytes": size, "sha256": ref["sha256"]}:
            event = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_keys, parse_constant=_constant)
            if isinstance(event, dict) and isinstance(event.get("properties"), dict):
                return event
    except (ArchiveReadError, ValueError, RecursionError):
        pass
    return None


def opencode_viewer_entries(graph: dict, run_root: Path, entries: list) -> list:
    """Return display-only records. No unregistered bytes or provider home files are read."""
    if not isinstance(graph.get("nodes"), list) or not isinstance(graph.get("edges"), list):
        return entries
    nodes = [node for node in graph["nodes"] if isinstance(node, dict) and _text(node.get("id"))]
    if not any(node.get("type") == "agent_message" and _attributes(node).get("provider") == "opencode"
               for node in nodes):
        return entries
    if any(node.get("type") == "session" and _attributes(node).get("content_capture_mode") not in (None, "full")
           for node in nodes):
        return entries
    counts = Counter(node["id"] for node in nodes)
    by_id = {node["id"]: node for node in nodes if counts[node["id"]] == 1}
    edges = [edge for edge in graph["edges"] if isinstance(edge, dict) and
             _text(edge.get("source")) and _text(edge.get("target")) and not edge.get("inferred")]
    authors = {}
    for edge in edges:
        if edge.get("relation") != "PRODUCED_ASSISTANT_MESSAGE":
            continue
        source, target = by_id.get(edge["source"], {}), by_id.get(edge["target"], {})
        agent, message = _attributes(source), _attributes(target)
        session, mid = message.get("session_id"), message.get("message_id")
        if (source.get("type") == "agent" and target.get("type") == "agent_message" and
                agent.get("provider") == message.get("provider") == "opencode" and
                message.get("role") == "assistant" and _text(mid) and _text(session) and
                agent.get("session_id") == session and source["id"] == f"agent:opencode:session:{session}" and
                target["id"] == f"agent-message:opencode:{session}:{mid}"):
            authors[source["id"], mid] = session
    if not authors:
        return entries

    owners = {owner for owner, _ in authors}
    removed = {edge["target"] for edge in edges if edge.get("relation") in
               {"OBSERVED_MESSAGE_REMOVED", "OBSERVED_MESSAGE_PART_REMOVED"}}
    event_edges = [edge for edge in edges if edge["source"] in owners and
                   edge.get("relation") == "OBSERVED_PROVIDER_EVENT" and type(edge.get("first_sequence")) is int]
    # Prefer recent replies during a long live session. Reject ambiguous reference declarations.
    declarations = Counter(node.get("attributes", {}).get("path") for node in nodes if
                           node.get("type") == "observed_content" and
                           isinstance(node.get("attributes"), dict) and _text(node["attributes"].get("path")))
    budget = 8 * 1024 * 1024
    typed, blocked = set(), set()
    samples = defaultdict(list)
    for edge in sorted(event_edges, key=lambda e: e["first_sequence"], reverse=True)[:512]:
        ref = viewer_content_reference(by_id.get(edge["target"], {}))
        if (not ref or ref["content_kind"] != "opencode.bus_event" or ref["complete_from_source"] is not True
                or ref["suffix"] != "json" or declarations[ref["safe_relative_path"]] != 1
                or not 0 < ref["size_bytes"] <= min(budget, 1024 * 1024)):
            continue
        budget -= ref["size_bytes"]
        event = _provider_event(run_root, ref)
        if not event:
            continue
        props, owner = event["properties"], edge["source"]
        if event.get("type") == "message.part.updated" and isinstance(props.get("part"), dict):
            part = props["part"]
            mid, pid, session = part.get("messageID"), part.get("id"), part.get("sessionID")
            if not all(_text(value) for value in (mid, pid, session)):
                continue
            key = owner, mid, pid
            if authors.get((owner, mid)) != session or props.get("sessionID", session) != session:
                continue
            if part.get("type") != "text" or part.get("ignored") or part.get("synthetic"):
                blocked.add(key)
                continue
            typed.add(key)
            timing = part.get("time")
            completed = isinstance(timing, dict) and type(timing.get("end")) is int
            body = part.get("text")
        elif event.get("type") == "message.part.delta" and props.get("field") == "text":
            mid, pid, session = props.get("messageID"), props.get("partID"), props.get("sessionID")
            if not all(_text(value) for value in (mid, pid, session)) or authors.get((owner, mid)) != session:
                continue
            key = owner, mid, pid
            completed, body = False, props.get("delta")
        else:
            continue
        if _text(body):
            samples[key].append((completed, edge["first_sequence"], body, edge, ref))

    # A delta alone might belong to reasoning. Require a separately typed text part and never join deltas.
    parts = defaultdict(list)
    for owner, mid, pid in typed - blocked:
        session = authors[owner, mid]
        if (f"agent-message:opencode:{session}:{mid}" in removed or
                f"message-part:opencode:{session}:{mid}:{pid}" in removed):
            continue
        values = samples[owner, mid, pid]
        if not values or len({body for final, _, body, _, _ in values if final}) > 1:
            continue
        sample = max(values, key=lambda row: (row[0], row[1]))
        parts[owner, mid].append((pid, sample))

    display = list(entries)
    with_native = {owner for owner, _ in parts}
    with_hooks = set()
    hook_refs = defaultdict(set)
    for edge in edges:
        if edge["source"] not in with_native or edge.get("relation") != "PRODUCED_ASSISTANT_TEXT":
            continue
        ref = viewer_content_reference(by_id.get(edge["target"], {}))
        if (ref and ref["content_kind"] == "opencode.completed_text" and
                type(edge.get("first_sequence")) is int and isinstance(edge.get("first_seen"), str)):
            hook_refs[edge["source"], edge.get("first_sequence"), edge.get("first_seen")].add(ref["sha256"])
    existing_keys = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or entry.get("provider") != "opencode" or not _text(entry.get("source_id")):
            continue
        owner = entry["source_id"]
        if owner not in with_native:
            continue
        preview = entry.get("conversation_preview")
        if not isinstance(preview, dict):
            continue
        visible, observations = [], []
        messages = entry.get("dashboard_chat_messages", preview.get("messages"))
        if not isinstance(messages, list):
            continue
        for message in messages:
            if not isinstance(message, dict):
                continue
            occurrence = message.get("occurrence_id")
            if _text(occurrence):
                existing_keys.add(occurrence)
            text, ordinal, stamp = message.get("text"), message.get("ordinal"), message.get("timestamp")
            if (message.get("kind") == "assistant_message" and _text(text) and
                    type(ordinal) is int and isinstance(stamp, str) and
                    hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()
                    in hook_refs[owner, ordinal, stamp]):
                # This identifies the hook's own archived observation, not the native part it might describe.
                observations.append({**message, "hook_kind": "opencode.completed_text"})
                with_hooks.add(owner)
            else:
                visible.append(message)
        if observations:
            display[index] = {**entry, "dashboard_chat_messages": visible,
                              "dashboard_hook_observations": observations}

    extra = []
    for (owner, mid), pieces in sorted(parts.items(), key=lambda row: min(p[1][1] for p in row[1])):
        pieces.sort(key=lambda p: p[1][1])
        source = by_id[owner]
        identity = _agent_identity("opencode", source)
        for pid, (final, ordinal, body, edge, ref) in pieces:
            occurrence = "opencode:" + json.dumps([authors[owner, mid], mid, pid], separators=(",", ":"))
            if occurrence in existing_keys:
                continue
            message = {"kind": "assistant_message", "phase": "response", "content_state": "plaintext",
                       "sender": identity["agent_path"], "recipient": None, "ordinal": ordinal,
                       "timestamp": edge.get("first_seen"), "text": body, "occurrence_id": occurrence,
                       "dashboard_text_state": "complete" if final and len(pieces) == 1 else "partial"}
            extra.append({"provider": "opencode", "source_id": owner, "source_type": "agent",
                          "source_name": source.get("name"), "relation": "OBSERVED_PROVIDER_EVENT",
                          "first_sequence": ordinal, "first_seen": edge.get("first_seen"),
                          "path": ref["safe_relative_path"], "sha256": ref["sha256"],
                          "size_bytes": ref["size_bytes"], "content_kind": ref["content_kind"],
                          "dashboard_chat_messages": [message],
                          "conversation_preview": {**identity, "messages": [] if owner in with_hooks else [message],
                                                   "message_count": 0 if owner in with_hooks else 1,
                                                   "messages_truncated": False}, "viewer_only": True})
    return [*display, *extra] if extra else display
