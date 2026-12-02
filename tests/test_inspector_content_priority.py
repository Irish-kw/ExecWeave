"""Role discovery stays usable without pushing selected evidence out of view."""
from __future__ import annotations

import pytest

from test_delivery_status_browser import load, page, receipt
from test_run_guide import show

__all__ = ['page']
pytestmark = pytest.mark.viewer_e2e


@pytest.mark.parametrize('width,height', [(1500, 1000), (1800, 1100), (1024, 900)])
def test_selected_content_stays_above_the_fold_without_losing_advanced_search(page, tmp_path, width, height):
    page.set_viewport_size({'width': width, 'height': height})
    graph = load(page, expand_delivery=False)
    receipt(page, tmp_path, 'failed')
    page.get_by_text("Start with roles", exact=True).click()
    page.get_by_label('Find role in run guide').fill('A')
    page.evaluate("window.savedRoleButton=document.querySelector('#execweave-run-guide-roles button')")
    page.evaluate("window.__execweaveAgentPanel.render(window.__execweaveCore.getDisplayGraph().nodes.find(n=>n.id==='a'))")
    guide = page.locator('#execweave-run-guide')
    body = page.locator('#details')
    assert guide.evaluate('n=>n.open')  # Never auto-collapse a reader's disclosure.
    assert page.get_by_label('Find role in run guide').input_value() == 'A'
    assert page.evaluate("window.savedRoleButton===document.querySelector('#execweave-run-guide-roles button')")
    assert 'export failed' in page.locator('#execweave-delivery-summary').inner_text().lower()
    page.get_by_role('tab', name='Execution graph', exact=True).click()
    assert body.bounding_box()['y'] < height - 150
    assert not guide.is_visible()
    assert not page.locator('#execweave-delivery-summary').is_visible()
    assert 'old answer' in body.inner_text()
    answer = page.locator('#details .execweave-agent-body').last.bounding_box()
    viewport = page.locator('#inspector').bounding_box()
    assert viewport['y'] <= answer['y']
    assert answer['y'] + answer['height'] <= viewport['y'] + viewport['height']
    assert not page.locator('#details #execweave-run-guide').count()
    page.get_by_role('tab', name='Advanced', exact=True).click()
    assert page.get_by_label('Find role in run guide').input_value() == 'A'
    assert page.evaluate('window.__execweaveCore.getGraph()') == graph


def test_advanced_guide_remains_separate_from_selection_and_preserves_reading_after_clear(page):
    show(page)
    assert page.locator('#execweave-run-guide').evaluate('n=>n.open')
    assert page.locator('#execweave-run-evidence #execweave-run-guide').is_visible()
    page.locator('#execweave-run-guide-roles button[data-agent-id="a"]').click()
    page.get_by_role('button', name='View selection evidence', exact=True).click()
    selection = page.locator('#execweave-selection-evidence #details')
    before = selection.inner_text()
    assert before
    page.keyboard.press('Escape')
    page.wait_for_function("!document.querySelector('#nodes .node.selected')")
    assert page.locator('#execweave-run-guide').evaluate('n=>n.open')
    assert selection.inner_text() == before
    page.get_by_role('tab', name='Run evidence', exact=True).click()
    assert page.locator('#execweave-run-evidence #execweave-run-guide').is_visible()


def test_live_refresh_does_not_replace_guide_or_move_manual_camera(page):
    graph = show(page)
    page.get_by_role('tab', name='Execution graph', exact=True).click()
    page.locator('#zoom-in').click()
    page.wait_for_timeout(300)
    camera = page.locator('#viewport').get_attribute('transform')
    page.get_by_role('tab', name='Advanced', exact=True).click()
    page.get_by_label('Find role in run guide').fill('Same')
    page.locator('#execweave-run-guide-roles button[data-agent-id="b"]').click()
    page.evaluate("window.roleGuide=document.getElementById('execweave-run-guide')")
    page.evaluate("()=>{window.__execweaveDashboard.onPayload({});window.__execweaveCore.selectNode('b')}")
    assert page.evaluate("window.roleGuide===document.getElementById('execweave-run-guide')")
    assert page.get_by_label('Find role in run guide').input_value() == 'Same'
    assert page.locator('#execweave-run-guide').evaluate('n=>n.open')
    assert page.locator('#viewport').get_attribute('transform') == camera
    assert page.evaluate('window.__execweaveCore.getGraph()') == graph
