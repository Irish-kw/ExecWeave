import hashlib
import json

from execweave.viewer_claude_turns import claude_viewer_entries


def test_render_native_claude_turns_and_keep_additional_hook_occurrences(tmp_path):
    records = [
        ("user", "user", "repeat"),
        ("assistant", "assistant", "ok"),
        ("api-request-blob", "user", "model input wrapper"),
        ("user", "user", "repeat"),
    ]
    messages, lines = [], []
    base = {"provider": "claude", "source_id": "agent:Claude"}
    for index, (row_type, role, text) in enumerate(records):
        stamp = f"2026-12-02T08:00:0{index}Z"
        lines.append(json.dumps({"type": row_type, "sessionId": "native-1", "timestamp": stamp,
                                 "message": {"role": role, "content": text}}))
        messages.append({"kind": role + "_message", "ordinal": 50 + index, "timestamp": stamp, "text": text})
    content = "\n".join(lines).encode()
    digest = hashlib.sha256(content).hexdigest()
    path = tmp_path / "content" / "sha256" / (digest + ".txt")
    path.parent.mkdir(parents=True)
    path.write_bytes(content)
    entries = []
    for seq, kind, role, text in [(1, "user_prompt", "user", "repeat"),
                                  (2, "user_prompt", "user", "repeat"),
                                  (3, "user_prompt", "user", "repeat"),
                                  (4, "assistant_display_delta", "assistant", "ok"),
                                  (5, "assistant_final_response", "assistant", "ok"),
                                  (65, "user_prompt", "user", "repeat")]:
        stamp = f"stamp-{seq}"
        entries.append({**base, "content_kind": "claude." + kind, "sha256": hashlib.sha256(text.encode()).hexdigest(),
                        "first_sequence": seq, "first_seen": stamp})
        messages.append({"kind": role + "_message", "ordinal": seq, "timestamp": stamp, "text": text})
    entry = {**base, "content_kind": "claude.conversation_transcript.main", "first_sequence": 50,
             "first_seen": "2026-12-02T08:01:00Z", "sha256": digest, "size_bytes": len(content),
             "path": path.relative_to(tmp_path).as_posix(),
             "conversation_preview": {"provider_native_id": "native-1", "messages": messages}}
    entries.append(entry)
    rendered = claude_viewer_entries(tmp_path, entries)[-1]
    assert [m["ordinal"] for m in rendered["dashboard_chat_messages"]] == [50, 51, 53]
    assert [m["ordinal"] for m in rendered["dashboard_hook_observations"]] == [1, 2, 3, 4, 5, 65]
    assert "dashboard_chat_messages" not in entry
    path.write_bytes(b"x" * len(content))
    damaged = claude_viewer_entries(tmp_path, entries)[-1]
    assert damaged["dashboard_transcript_unverified"]
    assert damaged["dashboard_chat_messages"] == []
    assert damaged["dashboard_hook_observations"] == rendered["dashboard_hook_observations"]


def _native_row(role, body, uuid=None, **extra):
    return {"type": role, "sessionId": "s", "timestamp": "2026-12-02T15:10:20Z",
            "message": {"role": role, "content": body}, **({"uuid": uuid} if uuid else {}), **extra}


def _snapshot(root, rows, *, sequence=10, extra=b"", messages=None):
    blob = b"".join(json.dumps(row).encode() + b"\n" for row in rows) + extra
    digest = hashlib.sha256(blob).hexdigest()
    path = root / "content" / "sha256" / (digest + ".txt")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)
    return {"source_id": "a", "provider": "claude", "content_kind": "claude.conversation_transcript.main",
            "path": path.relative_to(root).as_posix(), "sha256": digest, "size_bytes": len(blob),
            "first_sequence": sequence, "last_sequence": sequence,
            "conversation_preview": {"provider_native_id": "s", "messages": messages or []}}


def _chat(entries):
    return [m["text"] for e in entries for m in e.get("dashboard_chat_messages", [])]


def test_render_missing_and_duplicate_preview_occurrences_from_native_rows(tmp_path):
    rows = [_native_row("user", "repeat", "1"), _native_row("assistant", "answer", "2"),
            _native_row("user", "repeat", "3"), _native_row("user", "repeat", "1"),
            _native_row("user", "from another session", "4", sessionId="other"),
            _native_row("user", "notification", promptSource="system"), _native_row("assistant", "side", isSidechain=True),
            _native_row("user", "metadata", isMeta=True), _native_row("user", "summary", isCompactSummary=True),
            _native_row("assistant", [{"type": "tool_use", "text": "tool"}]),
            _native_row("user", [{"type": "tool_result", "content": "tool"}, {"type": "text", "text": "metadata"}]),
            _native_row("user", "wrapped input", type="api-request-blob"),
            _native_row("assistant", [{"type": "thinking", "text": "hidden"}, {"type": "text", "text": "visible"}])]
    preview = [{"kind": "user_message", "text": "bogus", "occurrence_id": key} for key in ("a", "b")]
    item = _snapshot(tmp_path, rows, messages=preview)
    spurious = {**item, "content_kind": "claude.user_prompt", "first_seen": "time"}
    assert _chat(claude_viewer_entries(tmp_path, [item, spurious])) == ["repeat", "answer", "repeat", "visible"]


def test_overlapping_archives_reuse_verified_bytes_and_prioritize_latest(tmp_path, monkeypatch):
    from execweave import viewer_claude_turns as turns
    prefix = [_native_row("user", "same"), _native_row("user", "same")]
    old = _snapshot(tmp_path, prefix)
    new = _snapshot(tmp_path, prefix + [_native_row("assistant", "latest")], sequence=100)
    shadow = {**new, "first_sequence": 95, "last_sequence": 95}
    reads = []
    original = turns._read

    def traced(root, path, size, **opts):
        reads.append(path)
        return original(root, path, size, **opts)

    monkeypatch.setattr(turns, "_read", traced)
    result = claude_viewer_entries(tmp_path, [old, shadow, new])
    assert _chat(result) == ["same", "same", "latest"]
    assert reads == [new["path"], old["path"]]
    monkeypatch.setattr(turns, "_READ_LIMIT", new["size_bytes"])
    limited = claude_viewer_entries(tmp_path, [old, shadow, new])
    assert _chat(limited) == ["same", "same", "latest"]
    assert limited[0]["dashboard_transcript_state"] == "viewer_limit"
    assert limited[1]["dashboard_transcript_state"] == "verified" and not limited[0]["dashboard_transcript_unverified"]


def test_viewer_limit_empty_archive_partial_line_and_corrupt_data(tmp_path, monkeypatch):
    from execweave import viewer_claude_turns as turns
    body = _native_row("user", "kept")
    partial = _snapshot(tmp_path, [body], extra=b'{"type":"assistant')
    empty = _snapshot(tmp_path, [_native_row("user", "not authored", type="api-request-blob")])
    damaged = _snapshot(tmp_path, [body], extra=b'{not valid}\n{}\n')
    assert claude_viewer_entries(tmp_path, [empty])[0]["dashboard_transcript_state"] == "verified_empty"
    assert claude_viewer_entries(tmp_path, [damaged])[0]["dashboard_transcript_state"] == "failed"
    result = claude_viewer_entries(tmp_path, [partial])
    assert _chat(result) == ["kept"] and result[0]["dashboard_transcript_state"] == "partial_line"
    monkeypatch.setattr(turns, "_FILE_LIMIT", 1)
    result = claude_viewer_entries(tmp_path, [partial])
    assert not _chat(result) and result[0]["dashboard_transcript_state"] == "viewer_limit"


def test_all_verified_turns_available_for_pagination_without_preview(tmp_path):
    entry = _snapshot(tmp_path, [_native_row("user", "question " + str(n)) for n in range(121)])
    assert _chat(claude_viewer_entries(tmp_path, [entry])) == ["question " + str(n) for n in range(121)]


def test_hook_only_archive_uses_exact_file_not_unmatched_preview_rows(tmp_path):
    text = "typed"
    content = text.encode()
    digest = hashlib.sha256(content).hexdigest()
    path = tmp_path / "content" / "sha256" / (digest + ".txt")
    path.parent.mkdir(parents=True)
    path.write_bytes(content)
    hook = {"provider": "claude", "source_id": "a", "content_kind": "claude.user_prompt",
            "sha256": digest, "size_bytes": len(content), "representation": "raw_utf8",
            "media_type": "text/plain; charset=utf-8", "path": path.relative_to(tmp_path).as_posix(),
            "first_sequence": 10, "first_seen": "stamp", "conversation_preview": {"messages": [
                {"kind": "user_message", "text": "API wrapper", "timestamp": "stamp", "ordinal": 10}]}}
    output = claude_viewer_entries(tmp_path, [hook])
    assert _chat(output) == [text]
    assert output[0]["dashboard_chat_messages"][0]["dashboard_hook_kind"] == "claude.user_prompt"


def test_cut_literal_number_escape_and_bad_preview_keys_preserve_complete_rows(tmp_path):
    row = _native_row("user", "kept")
    broken = [{"ordinal": value, "timestamp": "t", "kind": "assistant_message", "text": "not used"}
              for value in ([], {}, False)]
    broken += [{"ordinal": 1, "timestamp": [], "kind": {}, "text": "not used"}]
    for segment in (b'{"isMeta":tru', b'{"isMeta":fal', b'{"parentUuid":nu', b'{"n":1.',
                    b'{"n":-', b'{"a":"\\u00', b'{"t":"\xe2\x82'):
        raw = _snapshot(tmp_path, [row], messages=broken, extra=segment)
        got = claude_viewer_entries(tmp_path, [raw])
        assert _chat(got) == ["kept"]
        assert got[0]["dashboard_transcript_state"] == "partial_line"
        closed = _snapshot(tmp_path, [row], messages=broken, extra=segment + b"\n")
        assert claude_viewer_entries(tmp_path, [closed])[0]["dashboard_transcript_state"] == "failed"


def test_multi_session_hooks_keep_only_explicit_native_scope(tmp_path):
    def transcript(session):
        entry = _snapshot(tmp_path, [_native_row("user", "verified " + session, sessionId=session)])
        entry["conversation_preview"]["provider_native_id"] = session
        return entry

    def hook(session, body):
        data = body.encode()
        digest = hashlib.sha256(data).hexdigest()
        path = tmp_path / "content" / "sha256" / (digest + ".txt")
        path.write_bytes(data)
        return {"provider": "claude", "source_id": "a", "content_kind": "claude.user_prompt",
                "first_sequence": 99, "first_seen": "time", "size_bytes": len(data), "sha256": digest,
                "representation": "raw_utf8", "media_type": "text/plain", "path": path.relative_to(tmp_path).as_posix(),
                "provider_session_id": session}

    items = [transcript("first"), transcript("second"), hook("first", "scoped one"),
             hook("second", "scoped two"), hook(None, "unbound private hook"),
             hook("other", "foreign")]
    got = claude_viewer_entries(tmp_path, items)
    assert [e["dashboard_hook_observations"][0]["dashboard_hook_session"] for e in got[2:4]] == ["first", "second"]
    assert [e["dashboard_hook_observations"][0]["text"] for e in got[2:4]] == ["scoped one", "scoped two"]
    assert all(not e["dashboard_hook_observations"] and e["dashboard_transcript_state"] == "unknown_hook_session"
               for e in got[4:])
    assert _chat(got) == ["verified first", "verified second"]
    foreign = {**items[-1], "conversation_preview": {"provider_native_id": "other", "thread_id_source": "provider_native"}}
    single = claude_viewer_entries(tmp_path, [items[0], foreign])
    assert _chat(single) == ["verified first"] and single[1]["dashboard_transcript_state"] == "unknown_hook_session"
    only_hooks = claude_viewer_entries(tmp_path, items[2:5])
    assert [row[0]["dashboard_hook_session"] for e in only_hooks if (row := e["dashboard_hook_observations"])] == ["first", "second"]
    assert only_hooks[-1]["dashboard_transcript_state"] == "unknown_hook_session"

    missing_transcript = claude_viewer_entries(tmp_path, [
        items[0], items[2], items[3], {**items[4], "first_sequence": 100},
    ])
    assert missing_transcript[1]["dashboard_hook_observations"][0]["dashboard_hook_session"] == "first"
    for row in missing_transcript[2:]:
        assert row["dashboard_transcript_state"] == "unknown_hook_session"
        assert not row["dashboard_hook_observations"]

    collision = claude_viewer_entries(tmp_path, [items[0], items[2], items[2], hook("first", "different")])
    for row in collision[1:]:
        assert row["dashboard_transcript_state"] == "ambiguous_hook_occurrence"
        assert not row["dashboard_hook_observations"] and not row["dashboard_chat_messages"]

    child_id = "agent:claude:first:subagent:worker"
    child = _snapshot(tmp_path, [_native_row("assistant", "child reply", sessionId="first",
                                            agentId="worker", isSidechain=True)])
    child.update(source_id=child_id, content_kind="claude.conversation_transcript.subagent")
    child.pop("conversation_preview")
    with_child = claude_viewer_entries(tmp_path, [child, {**items[2], "source_id": child_id},
                                                 {**items[3], "source_id": child_id}])
    assert _chat(with_child) == ["child reply"]
    assert with_child[1]["dashboard_hook_observations"][0]["dashboard_hook_session"] == "first"
    assert not with_child[2]["dashboard_hook_observations"]
    assert with_child[2]["dashboard_transcript_state"] == "unknown_hook_session"

    main = {**items[0], "provider_session_id": "first"}
    main.pop("conversation_preview")
    assert _chat(claude_viewer_entries(tmp_path, [main])) == ["verified first"]
    conflicted = {**main, "provider_native_id": "second"}
    assert claude_viewer_entries(tmp_path, [conflicted])[0]["dashboard_transcript_state"] == "unknown_session"

    unknown = _snapshot(tmp_path, [_native_row("user", "foreign", sessionId="third")])
    unknown.pop("conversation_preview")
    for transcript_without_owner in (conflicted, unknown):
        result = claude_viewer_entries(tmp_path, [transcript_without_owner, hook("third", "foreign hook"),
                                                  {**hook(None, "unbound hook"), "first_sequence": 101}])
        assert [e["dashboard_transcript_state"] for e in result] == [
            "unknown_session", "unknown_hook_session", "unknown_hook_session",
        ]
        assert not _chat(result) and not any(e["dashboard_hook_observations"] for e in result)

    # Native producers reuse this root across sessions. When topology has
    # no native ID it can return that same display identifier in a preview.
    root = "agent:Claude Code"
    root_main = {**items[0], "source_id": root}
    root_hook = {**items[2], "source_id": root, "conversation_preview": {"provider_native_id": root}}
    ordinary = claude_viewer_entries(tmp_path, [root_main, root_hook])
    assert _chat(ordinary) == ["verified first"]
    assert ordinary[1]["dashboard_hook_observations"][0]["text"] == "scoped one"
    foreign_child = _snapshot(tmp_path, [_native_row("assistant", "second child", sessionId="second",
                                                      agentId="worker", isSidechain=True)])
    foreign_child.update(source_id="agent:claude:second:subagent:worker", content_kind="claude.conversation_transcript.subagent")
    foreign_child.pop("conversation_preview")
    unbound = {**items[4], "source_id": root, "first_sequence": 200}
    only_in_child = claude_viewer_entries(tmp_path, [root_main, foreign_child, unbound, root_hook])
    assert _chat(only_in_child) == ["verified first", "second child"]
    assert only_in_child[2]["dashboard_transcript_state"] == "unknown_hook_session"
    assert not only_in_child[2]["dashboard_hook_observations"]
    assert only_in_child[3]["dashboard_hook_observations"][0]["dashboard_hook_session"] == "first"
