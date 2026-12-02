from __future__ import annotations

import json

import pytest

from execweave.dashboard_shell import render_static_dashboard_html
from execweave.investigation_index import build_investigation_index
from test_investigation_workspace import browser_page, scenario

__all__ = ["browser_page"]


@pytest.mark.viewer_e2e
def test_raw_hook_observations_remain_readable_next_to_native_transcript(tmp_path, browser_page):
    graph, *_ = scenario(tmp_path)
    graph["nodes"].append({"id": "claude-root", "type": "agent", "name": "Claude"})
    native = {"kind": "assistant_message", "text": "Repeated answer."}
    entry = {"source_id": "claude-root", "provider": "claude", "conversation_preview": {"messages": [native]},
             "dashboard_chat_messages": [native], "dashboard_hook_observations": [
                 {**native, "hook_kind": "claude.assistant_display_delta", "ordinal": 1},
                 {**native, "hook_kind": "claude.assistant_final_response", "ordinal": 2},
             ]}
    browser_page.set_content(render_static_dashboard_html(graph, conversation_entries=[entry]))
    browser_page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = browser_page.locator("#execweave-agent-conversations")
    assert chat.locator(".transcript-body").all_text_contents() == ["Repeated answer."]
    chat.get_by_text("Claude hook observations (2)", exact=True).click()
    chat.locator(".hook-body").first.wait_for(state="visible")
    assert chat.locator(".hook-body").all_text_contents() == ["Repeated answer.", "Repeated answer."]
    assert chat.get_by_text("Displayed text", exact=True).is_visible()
    assert chat.get_by_text("Final response hook", exact=True).is_visible()


@pytest.mark.viewer_e2e
def test_transcript_reads_exact_correlated_messages_and_keeps_evidence_in_advanced(
    tmp_path, browser_page
):
    graph, _, sender, recipient, other = scenario(tmp_path, total=2)
    index = build_investigation_index(graph, tmp_path)
    first, second = [
        row["native_id"] for row in index["messages"] if row["target_id"] == recipient.id
    ]
    graph["nodes"].append({"id": "root", "type": "agent", "name": "Root"})
    bodies = ["  First recorded reply.\nSecond line.", "Next round after feedback.", "A separate peer."]
    messages = [
        {"kind": "user_message", "text": "A framework-generated request."},
        {
            "kind": "agent_message", "phase": "sent", "message_id": first,
            "sender": sender.id, "recipient": recipient.id, "text": bodies[0],
        },
        {
            "kind": "agent_message", "phase": "sent", "message_id": second,
            "sender": sender.id, "recipient": recipient.id, "text": bodies[1],
        },
        {
            "kind": "agent_message", "phase": "sent", "message_id": first,
            "sender": sender.id, "recipient": other.id, "text": bodies[2],
        },
    ]
    entries = [{"source_id": sender.id, "provider": "camel",
                "conversation_preview": {"thread_id": "thread-a", "messages": messages}}]
    entries.append({"source_id": "root", "provider": "claude", "conversation_preview": {
        "thread_id": "thread-root", "messages": [
            {"kind": "user_message", "text": "Discuss the proposal."},
            {"kind": "assistant_message", "text": "Final recorded summary."},
        ],
    }})
    page = browser_page
    page.set_content(render_static_dashboard_html(
        graph, conversation_entries=entries, investigation_index=index,
    ))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert chat.get_by_text("Discuss the proposal.", exact=True).is_visible()
    assert chat.get_by_text("Final recorded summary.", exact=True).is_visible()
    assert not chat.get_by_text("A framework-generated request.", exact=True).count()
    rendered = chat.locator("[data-message-kind='handoff'] .transcript-body").all_text_contents()
    assert sorted(rendered) == sorted(bodies)
    assert not chat.get_by_text("Evidence", exact=True).count()

    page.get_by_role("tab", name="Advanced", exact=True).click()
    page.get_by_role("tab", name="Handoff evidence", exact=True).click()
    evidence = page.locator("#execweave-advanced-conversations")
    evidence.get_by_role("combobox", name="Agent pair").select_option(
        value=json.dumps(sorted((sender.id, recipient.id)), separators=(",", ":")),
    )
    assert evidence.locator(".transcript-row").count() == 2
    evidence.get_by_text("Evidence", exact=True).first.click()
    assert evidence.get_by_role("button", name="Open recorded event", exact=True).first.is_visible()

    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    assert chat.locator("[data-message-kind='handoff']").count() == 3


@pytest.mark.viewer_e2e
def test_transcript_can_show_routing_without_claiming_readable_peer_text(browser_page):
    graph = {"session_id": "a-run", "edges": [], "nodes": [
        {"id": "a", "name": "A", "type": "agent", "attributes": {"agent_path": "/root/a"}},
        {"id": "b", "name": "B", "type": "agent", "attributes": {"agent_path": "/root/b"}},
    ]}
    messages = [
        {"kind": "assistant_message", "sender": "/root/a", "text": "A recorded response."},
        {"kind": "send_message", "sender": "/root/a", "recipient": "/root/b",
         "content_state": "provider_encrypted", "text": "opaque-source-placeholder"},
    ]
    entries = [{"source_id": "a", "provider": "codex",
                "conversation_preview": {"thread_id": "thread-a", "messages": messages}}]
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, conversation_entries=entries))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert chat.get_by_text("A recorded response.", exact=True).is_visible()
    assert chat.get_by_text("A → B", exact=True).is_visible()
    assert chat.get_by_text("The provider exposed routing information without a readable body.").is_visible()
    assert not chat.get_by_text("opaque-source-placeholder").count()


@pytest.mark.viewer_e2e
def test_shared_codex_daemon_recording_hides_unbound_turns_and_child_text(browser_page):
    graph = {"session_id": "mixed", "edges": [], "nodes": [
        {"id": name, "type": "agent", "name": name, "attributes": {"agent_path": path}}
        for name, path in (("root", "/root"), ("child", "/root/a"), ("b", "/root/b"), ("other", "/other"))
    ]}
    entries = [{"source_id": "root", "provider": "codex", "conversation_preview": {
        "agent_path": "/root", "provider_native_id": thread, "thread_id_source": "provider_native",
        "messages": [{"kind": "assistant_message", "text": "Unbound main reply."}],
    }} for thread in ("one", "two")]
    entries.extend([
        {"source_id": "child", "provider": "codex", "conversation_preview": {"messages": [
            {"kind": "assistant_message", "text": "Unbound child reply."},
            {"kind": "send_message", "sender": "/root/a", "recipient": "/root/b", "text": "Unbound peer body."},
        ]}},
        {"source_id": "other", "provider": "claude", "conversation_preview": {"messages": [
            {"kind": "assistant_message", "text": "Separately scoped response."},
        ]}},
    ])
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, conversation_entries=entries))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert chat.get_by_text("This recording contains multiple Codex sessions.", exact=False).is_visible()
    assert chat.locator(".transcript-body").all_text_contents() == ["Separately scoped response."]


@pytest.mark.viewer_e2e
def test_conflicting_sent_and_received_bodies_stay_in_evidence(tmp_path, browser_page):
    graph, _, sender, recipient, _ = scenario(tmp_path)
    index = build_investigation_index(graph, tmp_path)
    message_id = next(row["native_id"] for row in index["messages"] if row["target_id"] == recipient.id)
    messages = [
        {"kind": "agent_message", "message_id": message_id, "sender": sender.id,
         "recipient": recipient.id, "phase": phase, "text": text}
        for phase, text in (("sent", "Body as sent."), ("received", "Different body received."))
    ]
    entries = [{"source_id": sender.id, "provider": "camel",
                "conversation_preview": {"messages": messages}}]
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, conversation_entries=entries, investigation_index=index))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert chat.get_by_text("Recorded sources contain differing bodies.").is_visible()
    assert not chat.get_by_text("Body as sent.", exact=True).count()
    page.get_by_role("tab", name="Advanced", exact=True).click()
    page.get_by_role("tab", name="Handoff evidence", exact=True).click()
    evidence = page.locator("#execweave-advanced-conversations")
    conflict = evidence.locator(".transcript-row").filter(has_text="Recorded sources contain differing bodies.")
    conflict.get_by_text("Evidence", exact=True).click()
    assert conflict.get_by_text("Body as sent.", exact=True).is_visible()
    assert conflict.get_by_text("Different body received.", exact=True).is_visible()


@pytest.mark.viewer_e2e
def test_claude_result_belongs_to_the_same_recorded_recipient(browser_page):
    at = "2026-12-02T00:04:00Z"
    graph = {"session_id": "result", "nodes": [
        {"id": key, "name": key.upper(), "type": "agent", "attributes": {"agent_path": "/root/" + key}}
        for key in "abc"
    ], "edges": [
        {"id": "result", "source": "a", "target": "b", "count": 1, "relation": "RETURNED_AGENT_RESULT",
         "event_types": ["semantic.claude.subagent.result_returned"], "attributions": ["claude_hook"],
         "first_seen": at, "event_ids": ["return-1"]},
    ]}
    messages = [
        {"kind": "subagent_final_response", "sender": "/root/a", "recipient": "/root/" + recipient,
         "timestamp": at, "text": body}
        for recipient, body in (("c", "Addressed to C."), ("b", "Addressed to B."))
    ]
    entries = [{"source_id": "a", "provider": "claude", "conversation_preview": {"messages": messages}}]
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, conversation_entries=entries))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert chat.get_by_text("A → B", exact=True).is_visible()
    assert chat.get_by_text("Addressed to B.", exact=True).is_visible()
    assert not chat.get_by_text("Addressed to C.", exact=True).count()


@pytest.mark.viewer_e2e
def test_routed_input_is_not_duplicated_as_a_user_turn_and_preserves_time_order(browser_page):
    graph = {"session_id": "timing", "edges": [], "nodes": [
        {"id": key, "name": key.upper(), "type": "agent", "attributes": {"agent_path": "/root/" + key}}
        for key in "ab"
    ]}
    messages = [
        {"kind": "user_message", "sender": "/root/a", "recipient": "/root/b",
         "timestamp": "2026-12-02T00:04:00.000000001Z", "text": "A sends to B."},
        {"kind": "assistant_message", "sender": "/root/b", "occurrence_id": "a",
         "timestamp": "2026-12-02T00:04:00.000000002Z", "text": "B replies later."},
        {"kind": "assistant_message", "sender": "/root/b", "ordinal": 10,
         "timestamp": "2026-12-02T00:04:01Z", "text": "The agent answers the user."},
        {"kind": "user_message", "sender": "user", "recipient": "/root/b", "ordinal": 2,
         "timestamp": "2026-12-02T00:04:01Z", "text": "The user asks a follow-up."},
    ]
    entries = [{"source_id": "b", "provider": "claude", "conversation_preview": {"messages": messages}}]
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, conversation_entries=entries))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert chat.get_by_text("A → B", exact=True).is_visible()
    assert chat.locator(".transcript-body").all_text_contents() == [
        "A sends to B.", "B replies later.", "The user asks a follow-up.", "The agent answers the user.",
    ]


@pytest.mark.viewer_e2e
def test_advanced_retains_the_focused_evidence_row_during_refresh(tmp_path, browser_page):
    graph, _, sender, recipient, _ = scenario(tmp_path, total=2)
    old = build_investigation_index(graph, tmp_path)
    newer = json.loads(json.dumps(old))
    newer["messages"].pop()
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, investigation_index=newer))
    page.get_by_role("tab", name="Advanced", exact=True).click()
    page.get_by_role("tab", name="Handoff evidence", exact=True).click()
    rows = page.locator("#execweave-advanced-conversations .transcript-row")
    summary = rows.first.get_by_text("Evidence", exact=True)
    summary.focus()
    page.keyboard.press("Enter")
    page.evaluate("""index => {
        window.__execweaveInvestigation.setIndex(index);
        window.dispatchEvent(new CustomEvent('execweave:conversation-sync'));
    }""", old)
    assert rows.count() == 3
    assert summary.evaluate("element => element === document.activeElement && element.parentElement.open")


@pytest.mark.viewer_e2e
def test_finished_conversation_waits_for_final_sync_before_showing_empty(browser_page):
    page = browser_page
    page.set_content(render_static_dashboard_html({"session_id": "one", "nodes": [], "edges": []}))
    page.evaluate("""() => {
        window.__execweaveStaticMode = false;
        const panel = window.__execweaveDashboard.agentPanel;
        panel.refresh = async () => false;
        panel.getSynchronizationStatus = () => ({state:'finishing'});
    }""")
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert chat.get_by_text("The final conversation snapshot is still syncing.").is_visible()
    assert not chat.get_by_text("No published chat messages", exact=False).count()
    page.get_by_role("tab", name="Advanced", exact=True).click()
    page.get_by_role("tab", name="Handoff evidence", exact=True).click()
    advanced = page.locator("#execweave-advanced-conversations")
    assert advanced.get_by_text("The final conversation snapshot is still syncing.").is_visible()


@pytest.mark.viewer_e2e
def test_live_append_preserves_selected_text_in_an_existing_message(browser_page):
    graph = {"session_id": "copy", "edges": [], "nodes": [
        {"id": "a", "type": "agent", "name": "A"},
    ]}
    message = {"kind": "assistant_message", "text": "A phrase to copy.", "ordinal": 1}
    entry = {"source_id": "a", "provider": "codex", "conversation_preview": {"messages": [message]}}
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, conversation_entries=[entry]))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    entry["conversation_preview"]["messages"].append({
        "kind": "assistant_message", "text": "A newly published reply.", "ordinal": 2,
    })
    assert page.evaluate("""entry => {
        const text = document.querySelector('#execweave-agent-conversations .transcript-body').firstChild;
        const selected = window.getSelection();
        selected.setBaseAndExtent(text, 0, text, 8);
        window.__execweaveDashboard.agentPanel.setEntries([entry]);
        window.dispatchEvent(new CustomEvent('execweave:conversation-sync'));
        return selected.anchorNode === text && selected.toString() === 'A phrase';
    }""", entry)
    assert page.get_by_text("A newly published reply.", exact=True).is_visible()
