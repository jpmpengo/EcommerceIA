from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from product_intelligence.services.openai_visual_matching_client import (
    OpenAIVisualMatchingClient,
)


class OpenAIVisualMatchingClientTests(SimpleTestCase):

    @patch("product_intelligence.services.openai_visual_matching_client.VisualImageAccessibilityService.fetch_image_data_url", return_value="data:image/jpeg;base64,AAAA")
    def test_builds_multimodal_request_and_returns_matches(self, mock_fetch_image):
        sdk = Mock()
        parsed = Mock()
        parsed.model_dump.return_value = {
            "matches": [
                {
                    "offer_id": 296,
                    "visual_score": 25,
                    "same_product_probability": 5,
                    "classification": "rejected",
                    "evidence": "Phare avant seul.",
                    "differences": ["Aucun feu arriere visible."],
                },
            ],
        }
        item = Mock()
        item.type = "output_text"
        item.parsed = parsed
        message = Mock()
        message.type = "message"
        message.content = [item]
        response = Mock()
        response.output = [message]
        sdk.responses.parse.return_value = response

        client = OpenAIVisualMatchingClient(
            client=sdk,
            model="gpt-5.6-luna",
        )

        result = client.match(
            product_idea_name="Tapis de marche compacts sans poignées pour bureau et télétravail",
            references=[
                {
                    "product_name": "Kit eclairage 350 lm",
                    "image_url": "https://example.com/reference.jpg",
                },
            ],
            candidates=[
                {
                    "offer_id": 296,
                    "product_name": "Bicycle front light",
                    "image_url": "https://example.com/candidate.jpg",
                },
            ],
        )

        self.assertIn("sans poignées", str(sdk.responses.parse.call_args.kwargs["input"]).lower())
        self.assertEqual(
            result["matches"][0]["offer_id"],
            296,
        )
        call = sdk.responses.parse.call_args.kwargs
        self.assertEqual(call["model"], "gpt-5.6-luna")
        self.assertEqual(call["input"][0]["role"], "user")
        content = call["input"][0]["content"]
        self.assertTrue(any(x.get("type") == "input_image" for x in content))
        prompt = next(x["text"] for x in content if x.get("type") == "input_text")
        self.assertIn("type de produit", prompt.lower())
        self.assertIn("repères visuels", prompt.lower())
        self.assertIn("ne rejette pas", prompt.lower())

    @patch("product_intelligence.services.openai_visual_matching_client.VisualImageAccessibilityService.fetch_image_data_url", return_value="data:image/jpeg;base64,AAAA")
    def test_second_review_includes_additional_images(self, mock_fetch):
        sdk = Mock()
        parsed = Mock()
        parsed.model_dump.return_value = {"matches": [{"offer_id": 1, "classification": "probable"}]}
        sdk.responses.parse.return_value.output = [Mock(type="message", content=[Mock(type="output_text", parsed=parsed)])]
        client = OpenAIVisualMatchingClient(client=sdk, model="test-model")
        description = "GPS tracking " + "".join(chr(60) + "img src=" + chr(34) + url + chr(34) + chr(62) for url in ["https://example.com/extra.jpg", "https://example.com/extra.jpg", "https://example.com/main.jpg"])
        result = client.match(references=[dict(product_name="GPS collar", image_url="https://example.com/ref.jpg")], candidates=[dict(offer_id=1, product_name="GPS tracker", image_url="https://example.com/main.jpg", product_description=description, selected_variant={"vid": "V1"}, customer_problem="Locate pets", functional_requirements={"essential_functions": ["GPS"]})], product_idea_name="GPS collar", second_review=True)
        content = sdk.responses.parse.call_args.kwargs["input"][0]["content"]
        self.assertEqual(sum(item["type"] == "input_image" for item in content), 3)
        self.assertEqual(mock_fetch.call_count, 3)
        self.assertIn("DEUXIEME EXAMEN VISUEL", str(content))
        self.assertIn("Locate pets", str(content))
        self.assertIn("V1", str(content))
        self.assertEqual(result["matches"][0]["classification"], "probable")
