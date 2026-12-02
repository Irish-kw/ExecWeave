"""Select authored Claude turns from the copied provider transcripts for the Dashboard."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from .content_integrity import CONTENT_PATH, ArchiveReadError, _read, _unique_keys
from .conversation_preview_transcript import _MAX_PREVIEW_TEXT_CHARS

_HOOK_KIND = {
    "claude.user_prompt": "user_message",
    "claude.assistant_display_delta": "assistant_message",
    "claude.assistant_final_response": "assistant_message",
}
_MAIN = "claude.conversation_transcript.main"
_CHILD = "claude.conversation_transcript.subagent"
_FILE_LIMIT = 16 * 1024 * 1024
_READ_LIMIT = 32 * 1024 * 1024


def _bounded_text(body):
    if len(body) <= _MAX_PREVIEW_TEXT_CHARS:
        return {"text": body, "dashboard_text_state": "complete"}
    return {"text": body[:_MAX_PREVIEW_TEXT_CHARS - 1] + "…", "dashboard_text_state": "partial"}


def _authored_body(row, role):
    message = row.get("message")
    if (not isinstance(message, dict) or message.get("role") != role or row.get("isMeta")
            or row.get("isApiErrorMessage") or row.get("isCompactSummary")):
        return ""
    if role == "user" and (row.get("toolUseResult") is not None
                           or row.get("promptSource") in ("system", "hook", "teammate")
                           or row.get("turnOrigin") in ("task_notification", "hook", "teammate")):
        return ""
    content = message.get("content")
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    # A tool-result row may include explanatory text blocks supplied by the runtime.
    if role == "user" and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return ""
    return "\n".join(b["text"] for b in content if isinstance(b, dict)
                     and b.get("type") == "text" and isinstance(b.get("text"), str))


def _parse_transcript(payload):
    """Parse once per verified blob. Retain row identity without retaining tool payloads."""
    turns, prefix = [], hashlib.sha256()
    lines = payload.split(b"\n")
    state = "verified"
    for line_number, raw in enumerate(lines):
        prefix.update(raw + b"\n")
        if not raw.strip():
            continue
        try:
            row = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
        except (ValueError, RecursionError) as error:
            # An append can stop inside any token, including a literal, number,
            # or Unicode escape. Only the unterminated final record is optional.
            if (line_number == len(lines) - 1 and raw.lstrip().startswith(b"{")
                    and isinstance(error, (json.JSONDecodeError, UnicodeDecodeError))):
                state = "partial_line"
                break
            return "failed", []
        if not isinstance(row, dict) or row.get("type") not in ("user", "assistant"):
            continue
        role = row["type"]
        body = _authored_body(row, role)
        if not body.strip():
            continue
        session = row.get("sessionId")
        if not isinstance(session, str) or not session:
            continue
        uuid = row.get("uuid")
        identity = ("uuid:" + uuid if isinstance(uuid, str) and uuid
                    else "prefix:" + prefix.hexdigest())
        turns.append((session, row.get("agentId"), row.get("isSidechain"), line_number, {
            "kind": role + "_message", **_bounded_text(body),
            "timestamp": row.get("timestamp") if isinstance(row.get("timestamp"), str) else None,
            "ordinal": row.get("ordinal") if type(row.get("ordinal")) is int else None,
            "occurrence_id": identity,
        }))
    return state, turns


def _hook_text(payload):
    try:
        return "verified", payload.decode("utf-8")
    except UnicodeError:
        return "failed", ""


def _read_reference(root, entry, cache, remaining, parse):
    path, digest, size = entry.get("path"), entry.get("sha256"), entry.get("size_bytes")
    match = CONTENT_PATH.fullmatch(path) if isinstance(path, str) else None
    if not match or match[1] != digest or type(size) is not int or size < 0:
        return "failed", [], 0
    key = (path, digest, size, parse)
    if key in cache:
        return (*cache[key], 0)
    if size > min(_FILE_LIMIT, remaining):
        return "viewer_limit", [], 0
    try:
        fingerprint, payload = _read(root, path, size, collect=True)
        result = (parse(payload) if fingerprint == {"sha256": digest, "size_bytes": size}
                  else ("failed", []))
    except ArchiveReadError:
        result = ("failed", [])
    cache[key] = result
    return (*result, size)


def _sequence(entry, field):
    value = entry.get(field)
    return value if type(value) is int else -1


def _preview(entry):
    p = entry.get("conversation_preview")
    return p if isinstance(p, dict) else {}


def _child_scope(source):
    if source.startswith("agent:claude:"):
        parent, separator, child = source[len("agent:claude:"):].partition(":subagent:")
        if separator and parent and child and ":" not in parent and ":" not in child:
            return parent, child
    return None, None


def _session_claims(entry, parent, child):
    p = _preview(entry)
    transcript = entry.get("content_kind") in (_MAIN, _CHILD)
    preview_id = p.get("provider_native_id") if transcript or p.get("thread_id_source") in (None, "provider_native") else None
    # A child's native thread ID can be its agent ID. Its source ID names
    # both the owning session and that child. An explicit session ID must agree.
    # Agent topology falls back to the display source ID when the actor has no
    # native identifiers (in particular the fixed "agent:Claude Code" root).
    native = {parent if child and value == child else value for value in (entry.get("provider_native_id"), preview_id)
              if isinstance(value, str) and value and value != entry.get("source_id")}
    for session in (parent, entry.get("provider_session_id")):
        if isinstance(session, str) and session:
            native.add(session)
    return native


def _hook_scope_allowed(claims, known, mixed, has_transcript):
    if not claims:
        return not mixed and (bool(known) or not has_transcript)
    return len(claims) == 1 and claims <= known


def claude_viewer_entries(run_root: Path, entries: list) -> list:
    result = list(entries)
    by_source, snapshots = defaultdict(list), []
    sessions, evidence, source_snapshots = defaultdict(set), defaultdict(set), defaultdict(list)
    claims, child_sessions = {}, set()
    for i, entry in enumerate(entries):
        if not isinstance(entry, dict) or entry.get("provider") != "claude":
            continue
        source = entry.get("source_id")
        if not isinstance(source, str) or not source:
            continue
        by_source[source].append(i)
        result[i] = {**entry, "dashboard_chat_messages": [], "dashboard_hook_observations": []}
        parent, child = _child_scope(source)
        if parent and parent != "unknown":
            child_sessions.add(parent)
        claims[i] = _session_claims(entry, parent, child)
        evidence[source].update(claims[i])
        if entry.get("content_kind") in (_MAIN, _CHILD):
            snapshots.append(i)
            source_snapshots[source].append(i)

    # First spend the read budget on recently observed snapshots. Older copies can
    # still contribute earlier turns. A verified cumulative prefix or provider UUID
    # identifies an occurrence; equal timestamps or equal text alone never do.
    cache, seen = {}, set()
    remaining = _READ_LIMIT
    ordered = sorted(snapshots, key=lambda i: (_sequence(entries[i], "last_sequence"),
                                              _sequence(entries[i], "first_sequence")), reverse=True)
    for i in ordered:
        entry = entries[i]
        source = entry["source_id"]
        child = entry["content_kind"] == _CHILD
        _, agent = _child_scope(source)
        # Each archived transcript must identify its own session. A hook, or
        # even another transcript on the same display node, cannot select it.
        scope = claims[i]
        if len(scope) != 1 or child != bool(agent):
            result[i]["dashboard_transcript_state"] = "unknown_session"
            continue
        session, = scope
        sessions[source].add(session)
        state, turns, spent = _read_reference(run_root, entry, cache, remaining, _parse_transcript)
        remaining -= spent
        result[i]["dashboard_transcript_state"] = state
        result[i]["dashboard_transcript_unverified"] = state == "failed"
        matching = False
        for row_session, row_agent, sidechain, line, message in turns:
            if row_session != session:
                continue
            if child:
                # A child "user" row can be a parent assignment. Only identify
                # its own assistant text here; the handoff view handles routing.
                if row_agent != agent or sidechain is not True or message["kind"] != "assistant_message":
                    continue
            elif sidechain is True or row_agent:
                continue
            matching = True
            identity = (source, session, message["occurrence_id"])
            if identity in seen:
                continue
            seen.add(identity)
            seq = _sequence(entry, "first_sequence")
            result[i]["dashboard_chat_messages"].append({
                **message, "timestamp": message["timestamp"] or entry.get("first_seen"),
                "ordinal": message["ordinal"] if message["ordinal"] is not None else max(seq, 0) + line,
            })
        if state == "verified" and not matching:
            result[i]["dashboard_transcript_state"] = "verified_empty"

    for source, indices in by_source.items():
        # Without a transcript, explicitly scoped hooks can still identify
        # different sessions on one source. A hook cannot expand the set of
        # sessions identified by the source's validated transcript inventory.
        native_snapshots = source_snapshots[source]
        known = sessions[source] if native_snapshots else evidence[source]
        unknown_snapshot = any(result[i].get("dashboard_transcript_state") == "unknown_session" for i in native_snapshots)
        # All native Claude sessions share a root display node. A child in
        # another session makes unbound root hooks ambiguous, but never grants
        # those hooks (or a transcript) permission to claim its session.
        root_source = source == "agent:Claude Code" or any(entries[i]["content_kind"] == _MAIN for i in native_snapshots)
        possible = evidence[source] | child_sessions if root_source else evidence[source]
        mixed = len(possible) > 1 or unknown_snapshot
        candidates = defaultdict(list)
        for i in indices:
            e = entries[i]
            raw_kind = e.get("content_kind")
            kind = _HOOK_KIND.get(raw_kind) if isinstance(raw_kind, str) else None
            seq, stamp = _sequence(e, "first_sequence"), e.get("first_seen")
            if kind and seq >= 0 and isinstance(stamp, str):
                claimed = claims[i]
                session = next(iter(claimed), None)
                if not _hook_scope_allowed(claimed, known, mixed, bool(native_snapshots)):
                    result[i]["dashboard_transcript_state"] = "unknown_hook_session"
                    continue
                key = (seq, stamp, kind, session if mixed else None)
                candidates[key].append(i)
        refs = {}
        for key, owners in candidates.items():
            first = entries[owners[0]]
            if any(entries[i].get("sha256") != first.get("sha256")
                   or entries[i]["content_kind"] != first["content_kind"] for i in owners):
                for i in owners:
                    result[i]["dashboard_transcript_state"] = "ambiguous_hook_occurrence"
                continue
            refs[key] = (first["content_kind"], first.get("sha256"), owners[0])
        observations = {}
        for i in reversed(indices):
            messages = _preview(entries[i]).get("messages")
            for m in messages if isinstance(messages, list) else []:
                if not isinstance(m, dict) or not isinstance(m.get("text"), str):
                    continue
                ordinal, stamp, kind = m.get("ordinal"), m.get("timestamp"), m.get("kind")
                if type(ordinal) is not int or ordinal < 0 or not isinstance(stamp, str) or not isinstance(kind, str):
                    continue
                claimed = claims[i]
                session = next(iter(claimed), None)
                if not _hook_scope_allowed(claimed, known, mixed, bool(native_snapshots)):
                    continue
                key = (ordinal, stamp, kind, session if mixed else None)
                hook = refs.get(key)
                if key in observations or not hook:
                    continue
                if hashlib.sha256(m["text"].encode("utf-8", errors="surrogatepass")).hexdigest() != hook[1]:
                    continue
                observations[key] = (i, m)
        for key, hook in refs.items():
            if not hook:
                continue
            if key not in observations:
                i = hook[2]
                e = entries[i]
                if e.get("representation") != "raw_utf8" or not str(e.get("media_type", "")).startswith("text/plain"):
                    continue
                state, body, spent = _read_reference(run_root, e, cache, remaining, _hook_text)
                remaining -= spent
                if state != "verified" or not body.strip():
                    if state != "verified":
                        result[i]["dashboard_transcript_state"] = state
                    continue
                observations[key] = (i, {"ordinal": key[0], "timestamp": key[1], "kind": key[2],
                                         **_bounded_text(body)})
            i, message = observations[key]
            if native_snapshots or mixed or hook[0] == "claude.assistant_display_delta":
                observation = {**message, "hook_kind": hook[0]}
                if mixed:
                    observation["dashboard_hook_session"] = key[3]
                result[i]["dashboard_hook_observations"].append(observation)
            else:
                result[i]["dashboard_chat_messages"].append({**message, "dashboard_hook_kind": hook[0]})
    return result
