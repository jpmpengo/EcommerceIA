from unittest.mock import Mock
from django.test import TestCase
from product_intelligence.services.supplier_first_decision import SupplierFirstDecisionService


class SupplierFirstDecisionTests(TestCase):
    def check_decision(self, path, expected):
        engine = Mock()
        engine.recommend.return_value = dict(decision="recommend", summary="Produit viable", category_path=path, category_reason="Classification coherente")
        result = SupplierFirstDecisionService(engine).decide({}, dict(status="ready_for_opportunity"))
        self.assertEqual(result["decision"], expected)
        engine.recommend.assert_called_once()

    def test_valid_category(self):
        self.check_decision(["Maison", "Ustensiles", "Accessoires"], "ACCEPT")

    def test_missing_category(self):
        self.check_decision([], "REJECT")

    def test_incomplete_category(self):
        self.check_decision(["Maison", "Cuisine"], "REJECT")
