"""The graph side panel is reserved for the selection; run summaries stay usable."""
from __future__ import annotations

import pytest

from test_delivery_status_browser import load, page, receipt
from test_run_guide import show

__all__ = ['page']
pytestmark = pytest.mark.viewer_e2e


def graph_tab(page):
    page.get_by_role('tab', name='Execution graph', exact=True).click()


def overview_tab(page):
    page.get_by_role('tab', name='Run overview', exact=True).click()


@pytest.mark.parametrize('width,height', [(1500, 1000), (1800, 1100), (1024, 900)])
def test_selected_evidence_owns_the_side_panel_without_losing_guide_search(page, tmp_path, width, height):
    page.set_viewport_size({'width': width, 'height': height})
    graph = load(page, expand_delivery=False)
    receipt(page, tmp_path, 'failed')
    page.get_by_label('Find role in run guide').fill('A')
    page.evaluate("window.savedRoleButton=document.querySelector('#execweave-run-guide-roles button')")
    graph_tab(page)
    page.evaluate("window.__execweaveAgentPanel.render(window.__execweaveCore.getDisplayGraph().nodes.find(n=>n.id==='a'))")
    body = page.locator('#details')
    assert body.bounding_box()['y'] < height - 150
    assert 'old answer' in body.inner_text()
    answer = page.locator('#details .execweave-agent-body').last.bounding_box()
    viewport = page.locator('#inspector').bounding_box()
    assert viewport['y'] <= answer['y']
    assert answer['y'] + answer['height'] <= viewport['y'] + viewport['height']
    # Run-level summaries never sit between the reader and the selection.
    assert not page.locator('#inspector #execweave-run-guide').count()
    assert not page.locator('#inspector #execweave-delivery-status').count()
    assert not page.locator('#inspector #execweave-run-assessment').count()

    overview_tab(page)
    guide = page.locator('#execweave-run-guide')
    assert guide.evaluate('n=>n.open')  # Never auto-collapse a reader's disclosure.
    assert page.get_by_label('Find role in run guide').input_value() == 'A'
    assert page.evaluate("window.savedRoleButton===document.querySelector('#execweave-run-guide-roles button')")
    assert 'export failed' in page.locator('#execweave-delivery-summary').inner_text().lower()
    assert page.evaluate('window.__execweaveCore.getGraph()') == graph


def test_guide_selection_opens_on_the_graph_and_survives_clear(page):
    show(page)
    guide = page.locator('#execweave-run-guide')
    assert guide.evaluate('n=>n.open')
    page.locator('#execweave-run-guide-roles button[data-agent-id="a"]').click()
    page.get_by_role('button', name='Show on graph', exact=True).click()
    assert page.get_by_role('tab', name='Execution graph', exact=True).get_attribute('aria-selected') == 'true'
    assert page.locator('#details').inner_text().strip()
    page.keyboard.press('Escape')
    page.wait_for_function("!document.querySelector('#nodes .node.selected')")
    # The existing core retains readable details when graph highlighting clears.
    assert page.locator('#details').inner_text().strip()
    overview_tab(page)
    assert guide.evaluate('n=>n.open')
    assert guide.evaluate("n=>n.parentElement.closest('#execweave-run-overview')!==null")


def test_live_refresh_does_not_replace_guide_or_move_manual_camera(page):
    graph = show(page)
    graph_tab(page)
    page.locator('#zoom-in').click()
    page.wait_for_timeout(300)
    camera = page.locator('#viewport').get_attribute('transform')
    overview_tab(page)
    page.get_by_label('Find role in run guide').fill('Same')
    page.locator('#execweave-run-guide-roles button[data-agent-id="b"]').click()
    page.evaluate("window.roleGuide=document.getElementById('execweave-run-guide')")
    page.evaluate("()=>{window.__execweaveDashboard.onPayload({});window.__execweaveCore.selectNode('b')}")
    assert page.evaluate("window.roleGuide===document.getElementById('execweave-run-guide')")
    assert page.get_by_label('Find role in run guide').input_value() == 'Same'
    assert page.locator('#execweave-run-guide').evaluate('n=>n.open')
    assert page.locator('#viewport').get_attribute('transform') == camera
    assert page.evaluate('window.__execweaveCore.getGraph()') == graph
