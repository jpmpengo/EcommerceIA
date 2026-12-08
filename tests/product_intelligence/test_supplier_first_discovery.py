from unittest.mock import Mock

from django.test import SimpleTestCase

from product_intelligence.services.supplier_first_discovery import SupplierFirstDiscoveryService, SupplierFirstDiscoveryResponse


class SupplierFirstDiscoveryTests(SimpleTestCase):
    def test_discover_uses_cj_mcp_web_search_and_exploration_context(self):
        client = Mock()
        expected = {"candidates": [], "explored_categories": [], "exploration_summary": "Test"}
        client.generate.return_value = expected
        tools = [{"type": "mcp", "server_label": "cj", "server_url": "https://example.com/mcp/test", "allowed_tools": ["get_category_tree"], "require_approval": "never"}]
        context = {"remaining_targets": {"A": 5, "B": 3, "C": 2}, "previous_products": [], "remaining_references": 1000}
        service = SupplierFirstDiscoveryService(client=client, mcp_tools=tools)
        self.assertEqual(service.discover(context), expected)
        client.generate.assert_called_once_with(instructions=service.INSTRUCTIONS, context=context, response_model=SupplierFirstDiscoveryResponse, mcp_tools=tools, use_web_search=True)
