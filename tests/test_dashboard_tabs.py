"""Browser checks for tabs in the original Dashboard layout."""

import pytest

from execweave.dashboard_shell import render_static_dashboard_html
from test_investigation_workspace import browser_page, scenario


__all__ = ["browser_page"]


@pytest.mark.viewer_e2e
def test_tabs_keep_graph_details_and_raw_log_in_the_original_layout(tmp_path, browser_page):
    graph, events, agent, *_ = scenario(tmp_path)
    page = browser_page
    page.set_content(render_static_dashboard_html(graph))
    pane = page.locator("#graph-panel").bounding_box()
    details = page.locator("#inspector").bounding_box()
    logs = page.locator("#activity-panel").bounding_box()
    assert pane["height"] > 450
    assert details["x"] == pane["width"]
    assert details["y"] == pane["y"]
    assert logs["y"] == pane["y"] + pane["height"]
    assert logs["width"] == pane["width"] + details["width"]
    assert page.locator("#raw-log").is_visible()

    page.evaluate(
        """event => window.__execweaveDashboard.onPayload(
          {kind:'snapshot',raw_events:[{line:1,stream:'events.jsonl',event}]}
        )""",
        events[0],
    )
    page.locator("#raw-log .raw-row").click()
    assert page.locator("#inspector .current-title").last.is_visible()
    assert not page.get_by_text("Raw event JSON", exact=True).is_visible()
    page.get_by_role("button", name="Inspect in Advanced").click()
    assert page.get_by_text("Raw event JSON", exact=True).is_visible()
    assert page.get_by_role("tab", name="Selection evidence").evaluate("tab=>tab===document.activeElement")
    assert not page.get_by_role("combobox", name="Graph view").is_visible()
    page.get_by_role("tab", name="Execution graph").click()
    page.evaluate("id => window.__execweaveCore.selectNode(id)", agent.id)
    assert page.get_by_role("button", name="Inspect in Advanced").is_visible()
    assert not page.get_by_role("button", name="Runtime evidence").is_visible()
    assert not page.get_by_text("Start with roles", exact=True).is_visible()
    assert not page.get_by_role("combobox", name="Graph view").is_visible()


@pytest.mark.viewer_e2e
def test_advanced_keeps_filters_evidence_and_standalone_history_accessible(browser_page):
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
    page.get_by_role("tab", name="Agent conversations").click()
    assert not page.get_by_role("combobox", name="Graph view").is_visible()
    assert not page.get_by_role("tab", name="Agent history").is_visible()
    page.get_by_role("tab", name="Advanced").click()
    assert page.get_by_role("combobox", name="Graph view").is_visible()
    assert not page.get_by_role("button", name="Runtime evidence").is_visible()
    page.get_by_role("tab", name="Run evidence").click()
    assert page.get_by_role("button", name="Runtime evidence").is_visible()
    assert not page.get_by_label("Find role in run guide").is_visible()
    page.get_by_text("Start with roles", exact=True).click()
    assert page.get_by_label("Find role in run guide").is_visible()
    page.get_by_role("tab", name="Agent history").click()
    assert not page.get_by_role("combobox", name="Graph view").is_visible()
    assert page.get_by_role("combobox", name="Agent history").input_value() == "alpha"
    page.get_by_role("button", name="Browse recorded history").click()
    history = page.locator("#execweave-history-dialog")
    assert history.is_visible()
    history.locator("#execweave-history-list summary").click()
    assert "Recorded standalone history" in history.locator(".history-message-text").inner_text()
    history.get_by_role("button", name="Close history").click()
    page.get_by_role("tab", name="Filters").click()
    page.get_by_role("group", name="Activity filters").get_by_role("button", name="Process").click()
    page.get_by_role("button", name="View execution graph").click()
    assert page.locator("#activity-list").is_visible()
    assert not page.locator("#raw-log").is_visible()


@pytest.mark.viewer_e2e
def test_tabs_support_narrow_layout_and_keyboard_cycle(browser_page):
    page = browser_page
    page.set_viewport_size({"width": 440, "height": 820})
    page.set_content(render_static_dashboard_html({"nodes": [], "edges": []}))
    graph, conversations, advanced = page.get_by_role("tab").all()
    graph.focus()
    page.keyboard.press("ArrowRight")
    assert conversations.get_attribute("aria-selected") == "true"
    page.keyboard.press("End")
    assert advanced.get_attribute("aria-selected") == "true"
    assert page.get_by_role("combobox", name="Graph view").is_visible()
    assert page.get_by_role("group", name="Activity filters").is_visible()
    panel = page.locator("#execweave-advanced")
    assert panel.evaluate("element => element.scrollWidth === element.clientWidth")
    tools = panel.get_by_role("tablist", name="Advanced tools")
    tools.get_by_role("tab", name="Filters").focus()
    page.keyboard.press("ArrowRight")
    assert tools.get_by_role("tab", name="Agent history").get_attribute("aria-selected") == "true"
    assert page.get_by_text("This run has no published agent history yet.").is_visible()
    page.keyboard.press("End")
    assert tools.get_by_role("tab", name="Selection evidence").get_attribute("aria-selected") == "true"
    advanced.focus()
    page.keyboard.press("ArrowRight")
    assert graph.get_attribute("aria-selected") == "true"
    assert page.locator("#inspector").is_visible()
    assert page.locator("#raw-log").is_visible()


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
    assert tools.get_by_role("tab").all_text_contents() == [
        "Filters", "Agent history", "Run evidence", "Handoff evidence", "Selection evidence",
    ]
    tools.get_by_role("tab", name="Filters").focus()
    for label in ("Agent history", "Run evidence", "Handoff evidence"):
        page.keyboard.press("ArrowDown")
        assert tools.get_by_role("tab", name=label).evaluate("n=>n===document.activeElement")
        assert page.get_by_role("tabpanel", name=label, exact=True).is_visible()
    assert page.get_by_role("combobox", name="Agent pair").is_visible()
    assert not page.get_by_role("button", name="Runtime evidence").is_visible()
    page.get_by_role("tab", name="Execution graph", exact=True).click()
    advanced.click()
    assert tools.get_by_role("tab", name="Handoff evidence").get_attribute("aria-selected") == "true"
