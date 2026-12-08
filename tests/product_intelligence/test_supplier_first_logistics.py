from unittest.mock import Mock
from django.test import SimpleTestCase
from product_intelligence.services.supplier_first_logistics import SupplierFirstLogisticsService


class SupplierFirstLogisticsTests(SimpleTestCase):
    def test_get_variants_without_stock_filter(self):
        client = Mock()
        client.get_product_variants.return_value = [{'vid': 'V1', 'stock': 0}]
        service = SupplierFirstLogisticsService(client)
        result = service.get_variants({'supplier_product_id': 'P1'})
        self.assertEqual(result, client.get_product_variants.return_value)
        client.get_product_variants.assert_called_once_with(product_id='P1')

    def test_estimate_shipping_uses_common_estimator(self):
        service = SupplierFirstLogisticsService(Mock())
        service.shipping_estimator = Mock()
        result = service.estimate_shipping({'supplier_product_id': 'P1'}, {'vid': 'V1', 'variantWeight': 500}, 'FR', free_shipping=True)
        args = service.shipping_estimator.estimate.call_args.kwargs
        offer = args['offer']
        self.assertEqual(offer.supplier.name, 'CJdropshipping')
        self.assertEqual(offer.supplier_product_id, 'V1')
        self.assertEqual(offer.supplier_parent_product_id, 'P1')
        self.assertEqual(offer.stock_country, 'CN')
        self.assertEqual(offer.shipping_weight_grams, 500)
        self.assertIs(offer.free_shipping, True)
        self.assertEqual(args['destination_country'], 'FR')
        self.assertEqual(args['quantity'], 1)
        self.assertEqual(result, service.shipping_estimator.estimate.return_value)

    def test_estimate_selected_variant(self):
        service = SupplierFirstLogisticsService(client=Mock())
        service.estimate_shipping = Mock(return_value={"cost": 12})
        candidate = {"supplier_product_id": "P1", "selected_variant_id": "V1", "selected_variant_weight_grams": 450}
        result = service.estimate_selected_variant(candidate, "FR")
        self.assertEqual(result, {"cost": 12})
        service.estimate_shipping.assert_called_once_with(candidate, {"vid": "V1", "variantWeight": 450}, "FR", free_shipping=None)

    def test_estimate_selected_variant_without_vid(self):
        service = SupplierFirstLogisticsService(client=Mock())
        service.estimate_shipping = Mock()
        self.assertIsNone(service.estimate_selected_variant({"supplier_product_id": "P1"}, "FR"))
        service.estimate_shipping.assert_not_called()
