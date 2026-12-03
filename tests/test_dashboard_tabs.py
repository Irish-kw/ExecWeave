"""Browser checks for the Dashboard tabs.

The Execution graph tab keeps the original graph toolbar, alerts, search and
logs visible, and its side panel is reserved for the latest activity and the
selected item. Run-level summaries live in Run overview; the other tabs add
views without taking graph controls away.
"""

import pytest

from execweave.dashboard_shell import render_static_dashboard_html
from test_investigation_workspace import browser_page, scenario


__all__ = ["browser_page"]

# Graph controls the original Dashboard showed without any extra click.
ORIGINAL_FIRST_VIEW = (
    ("button", "Explore run"),
    ("button", "Runtime evidence"),
    ("button", "Content health"),
    ("button", "Share structure"),
    ("button", "Fit once"),
    ("button", "Arrange graph"),
    ("button", "Structured"),
    ("button", "Raw JSON"),
    ("textbox", "Search graph"),
)


@pytest.mark.viewer_e2e
def test_graph_tab_keeps_every_original_control_and_section_visible(tmp_path, browser_page):
    graph, events, agent, *_ = scenario(tmp_path)
    page = browser_page
    page.set_content(render_static_dashboard_html(graph))
    assert page.get_by_role("tab", name="Execution graph").get_attribute("aria-selected") == "true"
    for role, name in ORIGINAL_FIRST_VIEW:
        assert page.get_by_role(role, name=name, exact=True).is_visible(), name
    assert page.locator("#file-graph-filter").is_visible()
    assert page.locator("#execweave-workflow-controls select").is_visible()
    assert page.get_by_role("group", name="Activity filters").is_visible()
    # With nothing selected, the side panel shows the latest activity.
    assert page.locator("#current-title").is_visible()
    assert not page.locator("#inspector #execweave-run-guide").count()
    assert not page.locator("#inspector #execweave-run-assessment").count()
    # The structured transition log is the default, as in the original layout.
    assert page.locator("#activity-list").is_visible()
    assert not page.locator("#raw-log").is_visible()

    pane = page.locator("#graph-panel").bounding_box()
    details = page.locator("#inspector").bounding_box()
    logs = page.locator("#activity-panel").bounding_box()
    tabs = page.locator("#execweave-dashboard-tabs").bounding_box()
    assert pane["height"] > 400
    assert tabs["y"] + tabs["height"] <= pane["y"] + 1
    assert details["x"] == pane["width"]
    assert details["y"] == pane["y"]
    assert logs["y"] == pane["y"] + pane["height"]
    assert logs["width"] == pane["width"] + details["width"]

    page.evaluate("id => window.__execweaveCore.selectNode(id)", agent.id)
    assert page.locator("#details").inner_text().strip()
    assert page.locator("#inspector #details").is_visible()
    # Once an item is selected, the side panel shows only that item.
    assert not page.locator("#current-title").is_visible()

    page.get_by_role("tab", name="Run overview", exact=True).click()
    assert page.get_by_text("Start with roles", exact=True).is_visible()
    assert page.locator("#execweave-run-assessment").is_visible()
    page.get_by_role("tab", name="Execution graph", exact=True).click()

    page.get_by_role("button", name="Raw JSON", exact=True).click()
    page.evaluate(
        """event => window.__execweaveDashboard.onPayload(
          {kind:'snapshot',raw_events:[{line:1,stream:'events.jsonl',event}]}
        )""",
        events[0],
    )
    page.locator("#raw-log .raw-row").click()
    assert page.get_by_text("Raw event JSON", exact=True).is_visible()


@pytest.mark.viewer_e2e
def test_other_tabs_add_views_without_taking_graph_controls(browser_page):
    page = browser_page
    graph = {"session_id": "one", "nodes": [], "edges": []}
    entry = {
        "source_id": "alpha",
        "conversation_preview": {
            "agent_path": "/root/alpha",
            "messages": [{"kind": "assistant_message", "sender": "/root/alpha",
                          "text": "Recorded standalone history"}],
        },
    }
    page.set_content(render_static_dashboard_html(graph, conversation_entries=[entry]))
    page.get_by_role("tab", name="Advanced").click()
    tools = page.get_by_role("tablist", name="Advanced tools")
    assert tools.get_by_role("tab").all_text_contents() == ["Agent history", "Handoff evidence"]
    assert page.get_by_role("combobox", name="Agent history").input_value() == "alpha"
    page.get_by_role("button", name="Browse recorded history").click()
    history = page.locator("#execweave-history-dialog")
    assert history.is_visible()
    history.locator("#execweave-history-list summary").click()
    assert "Recorded standalone history" in history.locator(".history-message-text").inner_text()
    history.get_by_role("button", name="Close history").click()

    page.get_by_role("tab", name="Execution graph").click()
    # Nothing was moved out of the original layout by visiting other tabs.
    for role, name in ORIGINAL_FIRST_VIEW:
        assert page.get_by_role(role, name=name, exact=True).is_visible(), name
    assert page.locator("#inspector").evaluate("n => n.parentElement.id") == "execweave-execution-graph"


@pytest.mark.viewer_e2e
def test_tabs_support_narrow_layout_and_keyboard_cycle(browser_page):
    page = browser_page
    page.set_viewport_size({"width": 440, "height": 820})
    page.set_content(render_static_dashboard_html({"nodes": [], "edges": []}))
    graph, conversations, overview, advanced = page.get_by_role("tablist", name="Dashboard views").get_by_role("tab").all()
    graph.focus()
    page.keyboard.press("ArrowRight")
    assert conversations.get_attribute("aria-selected") == "true"
    page.keyboard.press("ArrowRight")
    assert overview.get_attribute("aria-selected") == "true"
    assert page.locator("#execweave-run-overview").evaluate("element => element.scrollWidth === element.clientWidth")
    page.keyboard.press("End")
    assert advanced.get_attribute("aria-selected") == "true"
    panel = page.locator("#execweave-advanced")
    assert panel.evaluate("element => element.scrollWidth === element.clientWidth")
    tools = panel.get_by_role("tablist", name="Advanced tools")
    tools.get_by_role("tab", name="Agent history").focus()
    page.keyboard.press("ArrowRight")
    assert tools.get_by_role("tab", name="Handoff evidence").get_attribute("aria-selected") == "true"
    page.keyboard.press("Home")
    assert tools.get_by_role("tab", name="Agent history").get_attribute("aria-selected") == "true"
    assert page.get_by_text("This run has no published agent history yet.").is_visible()
    advanced.focus()
    page.keyboard.press("ArrowRight")
    assert graph.get_attribute("aria-selected") == "true"
    assert page.locator("#inspector").is_visible()
    assert page.locator("#activity-list").is_visible()


@pytest.mark.viewer_e2e
def test_advanced_history_updates_when_live_entries_arrive(browser_page):
    page = browser_page
    page.set_content(render_static_dashboard_html({"nodes": [], "edges": []}))
    page.evaluate("""() => {
        window.__execweaveStaticMode=false;
        window.fetch=async()=>({ok:true,status:200,json:async()=>({entries:[{
          source_id:'late-agent',conversation_preview:{
            agent_path:'/root/late',messages:[{text:'Recorded after opening Advanced'}],
          },
        }]})});
    }""")
    page.get_by_role("tab", name="Advanced").click()
    page.get_by_role("tab", name="Agent history").click()
    choice = page.get_by_role("combobox", name="Agent history")
    choice.wait_for()
    assert choice.input_value() == "late-agent"


@pytest.mark.viewer_e2e
def test_advanced_keyboard_navigation_keeps_the_readers_choice(browser_page):
    page = browser_page
    page.set_content(render_static_dashboard_html({"nodes": [], "edges": []}))
    advanced = page.get_by_role("tab", name="Advanced", exact=True)
    advanced.click()
    tools = page.get_by_role("tablist", name="Advanced tools")
    assert tools.get_attribute("aria-orientation") == "vertical"
    tools.get_by_role("tab", name="Agent history").focus()
    page.keyboard.press("ArrowDown")
    assert tools.get_by_role("tab", name="Handoff evidence").evaluate("n=>n===document.activeElement")
    assert page.get_by_role("tabpanel", name="Handoff evidence", exact=True).is_visible()
    assert page.get_by_role("combobox", name="Agent pair").is_visible()
    page.get_by_role("tab", name="Execution graph", exact=True).click()
    advanced.click()
    assert tools.get_by_role("tab", name="Handoff evidence").get_attribute("aria-selected") == "true"


@pytest.mark.viewer_e2e
def test_transcript_is_concise_filterable_and_keeps_full_text(tmp_path, browser_page):
    graph = {"session_id": "chat", "edges": [], "nodes": [
        {"id": "a", "name": "Planner", "type": "agent"},
        {"id": "b", "name": "Reviewer", "type": "agent"},
    ]}
    long_text = "\n".join(f"Step {n} of the migration plan." for n in range(1, 13))
    entries = [
        {"source_id": "a", "provider": "claude", "conversation_preview": {"thread_id": "t-a", "messages": [
            {"kind": "user_message", "text": "Plan the migration.", "timestamp": "2026-12-02T10:00:00Z"},
            {"kind": "assistant_message", "text": long_text, "timestamp": "2026-12-02T10:00:05Z"},
            {"kind": "assistant_message", "text": "Rollback first.", "timestamp": "2026-12-02T10:00:06Z"},
        ]}},
        {"source_id": "b", "provider": "claude", "conversation_preview": {"thread_id": "t-b", "messages": [
            {"kind": "user_message", "text": "Review the plan.", "timestamp": "2026-12-02T10:01:00Z"},
        ]}},
    ]
    page = browser_page
    page.set_content(render_static_dashboard_html(graph, conversation_entries=entries))
    page.get_by_role("tab", name="Agent conversations", exact=True).click()
    chat = page.locator("#execweave-agent-conversations")
    assert "4 messages" in chat.locator(".transcript-summary").first.inner_text()
    rows = chat.locator(".transcript-row")
    # A long message keeps its full text but is collapsed until expanded.
    long_row = rows.filter(has_text="Step 12 of the migration plan.")
    assert long_row.locator(".transcript-body").inner_text() == long_text
    body_box = long_row.locator(".transcript-body").bounding_box()
    more = long_row.get_by_role("button", name="Show more")
    assert more.is_visible()
    more.click()
    assert long_row.locator(".transcript-body").bounding_box()["height"] > body_box["height"]
    assert long_row.get_by_role("button", name="Show less").is_visible()
    # A follow-up on the same route is grouped under one header.
    follow_up = rows.filter(has_text="Rollback first.")
    assert "is-continued" in follow_up.get_attribute("class")
    assert not follow_up.locator(".transcript-meta").is_visible()

    chat.get_by_role("searchbox", name="Search messages").fill("review")
    assert rows.filter(has_text="Review the plan.").is_visible()
    assert not chat.get_by_text("Plan the migration.", exact=True).count()
    chat.get_by_role("searchbox", name="Search messages").fill("")
    chat.get_by_role("combobox", name="Conversation").select_option(label="User ↔ Planner")
    assert not chat.get_by_text("Review the plan.", exact=True).count()
    assert chat.get_by_text("Plan the migration.", exact=True).is_visible()
