from unittest import TestCase
from unittest.mock import Mock
from product_intelligence.services.supplier_functional_matching import SupplierFunctionalMatchingService


class SupplierFunctionalMatchingTests(TestCase):
    def test_complete_idea_and_cj_candidate_reach_openai(self):
        idea = Mock()
        idea.name = "Sechoir defroisseur"
        idea.customer_problem = "Secher et defroisser les vetements"
        idea.reason_to_study = "Solution portable"
        idea.target_customer = "Voyageurs"
        idea.supplier_search_keywords = ["portable dryer"]
        idea.category_path = ["Maison", "Entretien", "Soin du linge"]
        idea.functional_requirements = {
            "product_description": "Sechoir defroisseur portable",
            "essential_functions": ["sechage", "defroissage"],
            "technical_constraints": [],
            "optional_features": [],
            "acceptable_alternatives": [],
            "exclusion_criteria": [],
        }
        candidate = {
            "candidate_id": "P1",
            "name": "Portable dryer",
            "description": "Hot air drying",
            "search_data": {"id": "P1"},
            "product_detail": {"description": "Hot air drying and wrinkle removal"},
            "variants": [{"vid": "V1", "variantNameEn": "Wrinkle removal model"}],
        }
        client = Mock()
        client.generate.return_value = {"results": [{"candidate_id": "P1", "decision": "match", "reason": "Functions documented", "missing_features": []}]}
        result = SupplierFunctionalMatchingService(client).compare(idea, [candidate])
        self.assertEqual(result["results"][0]["decision"], "match")
        client.generate.assert_called_once()
        context = client.generate.call_args.kwargs["context"]
        self.assertEqual(context["idea"]["functional_requirements"], idea.functional_requirements)
        self.assertEqual(context["candidates"][0]["product_detail"], candidate["product_detail"])
        self.assertEqual(context["candidates"][0]["variants"], candidate["variants"])
