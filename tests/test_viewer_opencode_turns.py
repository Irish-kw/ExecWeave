"""A renderer can recover registered OpenCode observations without guessing their authors."""

import copy
import hashlib
import json

import pytest

from execweave.viewer_opencode_turns import opencode_viewer_entries


OWNER = "agent:opencode:session:one"


def fixture(root):
    graph = {"nodes": [{"id": OWNER, "type": "agent", "name": "Build", "attributes": {
        "session_id": "one", "provider": "opencode", "agent_role": "root"}}], "edges": []}
    for mid in ("msg1", "msg2"):
        target = "agent-message:opencode:one:" + mid
        graph["nodes"].append({"id": target, "type": "agent_message", "attributes": {
            "provider": "opencode", "session_id": "one", "message_id": mid, "role": "assistant"}})
        graph["edges"].append({"source": OWNER, "relation": "PRODUCED_ASSISTANT_MESSAGE", "target": target})

    def register(kind, value, seq):
        data = value.encode() if isinstance(value, str) else json.dumps(value).encode()
        digest = hashlib.sha256(data).hexdigest()
        path = f"content/sha256/{digest}." + ("txt" if isinstance(value, str) else "json")
        (root / path).parent.mkdir(exist_ok=True, parents=True)
        (root / path).write_bytes(data)
        target = "observed-content:" + kind + ":sha256:" + digest
        graph["nodes"].append({"id": target, "type": "observed_content", "attributes": {
            "content_kind": kind, "sha256": digest, "path": path, "size_bytes": len(data),
            "complete_from_source": True}})
        graph["edges"].append({"source": OWNER, "target": target, "first_sequence": seq,
                               "first_seen": f"2026-12-01T00:00:{seq:02d}Z", "relation":
                                   "OBSERVED_PROVIDER_EVENT" if kind == "opencode.bus_event" else
                                   "PRODUCED_ASSISTANT_TEXT"})
        return path

    return graph, register


def part(mid="msg1", pid="p", body="41", **overrides):
    return {"type": "message.part.updated", "properties": {"sessionID": "one", "part": {
        "sessionID": "one", "messageID": mid, "id": pid, "type": "text", "text": body,
        "time": {"start": 1, "end": 3}, **overrides}}}


def delta(body, pid="p"):
    return {"type": "message.part.delta", "properties": {
        "sessionID": "one", "messageID": "msg1", "partID": pid, "field": "text", "delta": body}}


def test_two_native_replies_and_a_hook_with_identical_text_stay_distinct(tmp_path):
    graph, register = fixture(tmp_path)
    register("opencode.bus_event", part(), 1)
    register("opencode.bus_event", part("msg2"), 2)
    register("opencode.completed_text", "41", 3)
    assistant = {"kind": "assistant_message", "ordinal": 3, "timestamp": "2026-12-01T00:00:03Z", "text": "41"}
    entries = [{"provider": "opencode", "source_id": OWNER, "conversation_preview": {"messages": [assistant]}}]
    original = copy.deepcopy(entries)
    projected = opencode_viewer_entries(graph, tmp_path, entries)
    assert entries == original
    assert projected[0]["dashboard_chat_messages"] == []
    assert projected[0]["dashboard_hook_observations"] == [{**assistant, "hook_kind": "opencode.completed_text"}]
    turns = [entry["dashboard_chat_messages"][0] for entry in projected[1:]]
    assert [turn["text"] for turn in turns] == ["41", "41"]
    assert len({turn["occurrence_id"] for turn in turns}) == 2
    assert all(turn["dashboard_text_state"] == "complete" for turn in turns)
    assert opencode_viewer_entries(graph, tmp_path, projected) == projected


def test_only_a_typed_part_can_surface_a_partial_delta(tmp_path):
    graph, register = fixture(tmp_path)
    register("opencode.bus_event", delta("text fragment"), 2)
    assert opencode_viewer_entries(graph, tmp_path, []) == []
    register("opencode.bus_event", part(body="", time={"start": 1}), 1)
    register("opencode.bus_event", delta("unknown text stream", pid="other"), 3)
    projected = opencode_viewer_entries(graph, tmp_path, [])
    partial, = projected[0]["dashboard_chat_messages"]
    assert partial["text"] == "text fragment" and partial["dashboard_text_state"] == "partial"
    register("opencode.bus_event", part(body="full reply"), 4)
    final, = opencode_viewer_entries(graph, tmp_path, [])[0]["dashboard_chat_messages"]
    assert final["text"] == "full reply" and final["dashboard_text_state"] == "complete"


@pytest.mark.parametrize("invalid", ["orphan", "hash", "owner", "role", "session", "reasoning", "ignored", "synthetic",
                                      "ambiguous", "removed", "conflicting-final", "metadata-only"])
def test_uncertain_or_unregistered_body_is_excluded(tmp_path, invalid):
    graph, register = fixture(tmp_path)
    update = part()
    if invalid in {"reasoning", "ignored", "synthetic", "session"}:
        change = {"reasoning": {"type": "reasoning"}, "ignored": {"ignored": True},
                  "synthetic": {"synthetic": True}, "session": {"sessionID": "other"}}
        update["properties"]["part"].update(change[invalid])
    path = register("opencode.bus_event", update, 1)
    if invalid == "orphan":
        graph["edges"].pop()
    elif invalid == "hash":
        (tmp_path / path).write_bytes((tmp_path / path).read_bytes().replace(b"41", b"42"))
    elif invalid == "owner":
        graph["edges"][-1]["source"] = "unrelated-agent"
    elif invalid == "role":
        graph["nodes"][1]["attributes"]["role"] = "user"
    elif invalid == "ambiguous":
        graph["nodes"].append(graph["nodes"][-1])
    elif invalid == "removed":
        graph["edges"].append({"source": "agent-message:opencode:one:msg1",
                               "target": "message-part:opencode:one:msg1:p",
                               "relation": "OBSERVED_MESSAGE_PART_REMOVED"})
    elif invalid == "conflicting-final":
        register("opencode.bus_event", part(body="other"), 2)
    elif invalid == "metadata-only":
        graph["nodes"].append({"id": "session", "type": "session", "attributes": {"content_capture_mode": "metadata_only"}})
    assert opencode_viewer_entries(graph, tmp_path, []) == []
