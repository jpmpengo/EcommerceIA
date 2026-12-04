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
        client.generate.return_value = {"results": [{"candidate_id": "P1", "decision": "match", "reason": "Functions documented", "missing_features": [], "documentation_uncertainty": False, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        result = SupplierFunctionalMatchingService(client).compare(idea, [candidate])
        self.assertEqual(result["results"][0]["decision"], "match")
        client.generate.assert_called_once()
        context = client.generate.call_args.kwargs["context"]
        self.assertEqual(context["idea"]["functional_requirements"], idea.functional_requirements)
        self.assertEqual(context["candidates"][0]["product_detail"], candidate["product_detail"])
        self.assertEqual(context["candidates"][0]["variants"], candidate["variants"])

    def test_collect_candidate_images_deduplicates_and_preserves_variant_labels(self):
        from unittest.mock import patch
        a = "https://example.com/a.jpg"
        b = "https://example.com/b.jpg"
        c = "https://example.com/c.jpg"
        d = "https://example.com/d.jpg"
        candidate = {"product_detail": {"bigImage": a, "productImageSet": [a, b], "productImage": [a, b]}, "description": chr(60)+"img src="+chr(34)+c+chr(34)+chr(62), "variants": [{"vid": "V1", "variantImage": a}, {"vid": "V2", "variantImage": d}]}
        with patch("product_intelligence.services.visual_image_accessibility.VisualImageAccessibilityService.fetch_image_data_url", side_effect=["data:image/png;base64,AAAA", "data:image/png;base64,BBBB", "data:image/png;base64,CCCC", None]) as fetch:
            images = SupplierFunctionalMatchingService.collect_candidate_images(candidate)
        self.assertEqual([call.args[0] for call in fetch.call_args_list], [a, b, c, d])
        self.assertEqual(len(images), 3)
        self.assertIn("Image principale", images[0]["label"])
        self.assertIn("Variante VID V1", images[0]["label"])
        self.assertIn("Galerie generale", images[1]["label"])
        self.assertIn("Description generale", images[2]["label"])

    def test_collect_candidate_images_limits_image_count(self):
        from unittest.mock import patch
        urls = [f"https://example.com/{i}.jpg" for i in range(50)]
        candidate = {"product_detail": {"productImageSet": urls}}
        with patch("product_intelligence.services.visual_image_accessibility.VisualImageAccessibilityService.fetch_image_data_url", return_value="data:image/png;base64,AAAA") as fetch:
            images = SupplierFunctionalMatchingService.collect_candidate_images(candidate)
        self.assertEqual(fetch.call_count, 40)
        self.assertEqual(len(images), 40)

    def test_collect_candidate_images_limits_total_encoded_size(self):
        from unittest.mock import patch
        urls = [f"https://example.com/{i}.jpg" for i in range(10)]
        candidate = {"product_detail": {"productImageSet": urls}}
        data = "data:image/png;base64," + "A" * (6 * 1024 * 1024)
        with patch("product_intelligence.services.visual_image_accessibility.VisualImageAccessibilityService.fetch_image_data_url", return_value=data):
            images = SupplierFunctionalMatchingService.collect_candidate_images(candidate)
        self.assertEqual(len(images), 6)
        self.assertLessEqual(sum(len(item["image_url"].encode("ascii")) for item in images), 40 * 1024 * 1024)

    def test_second_review_uses_images_and_structured_response(self):
        from unittest.mock import patch
        client = Mock()
        service = SupplierFunctionalMatchingService(client)
        candidate = {"candidate_id": "P1"}
        images = [{"label": "IMAGE 1", "image_url": "data:image/png;base64,AAAA"}]
        client.generate.return_value = {"results": [{"candidate_id": "P1", "selected_variant_id": "V1", "decision": "match", "reason": "Preuve documentaire trouvee", "missing_features": [], "documentation_uncertainty": False, "safety_uncertainty": False, "compliance_uncertainty": False}]}
        with patch.object(service, "collect_candidate_images", return_value=images) as collect:
            result = service.compare(Mock(), [candidate], second_review=True)
        collect.assert_called_once_with(candidate)
        client.generate.assert_called_once()
        options = client.generate.call_args.kwargs
        self.assertEqual(options["images"], images)
        self.assertFalse(options["use_web_search"])
        self.assertIn("alternatives OU", options["instructions"])
        self.assertEqual(result["results"][0]["decision"], "match")
        self.assertEqual(result["results"][0]["selected_variant_id"], "V1")

    def test_second_review_without_accessible_images_remains_uncertain(self):
        from unittest.mock import patch
        client = Mock()
        service = SupplierFunctionalMatchingService(client)
        with patch.object(service, "collect_candidate_images", return_value=[]):
            result = service.compare(Mock(), [{"candidate_id": "P1"}], second_review=True)
        self.assertEqual(result["results"][0]["decision"], "uncertain")
        self.assertIsNone(result["results"][0]["selected_variant_id"])
        client.generate.assert_not_called()
