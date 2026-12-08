from django.test import SimpleTestCase

from product_intelligence.services.openai_client import (
    OpenAIClient,
    OpportunityAIResponse,
)


class FakeParsedContent:

    type = "output_text"

    def __init__(
        self,
    ):
        self.parsed = OpportunityAIResponse(
            decision="study",
            summary="Opportunité à étudier.",
        )


class FakeMessageOutput:

    type = "message"

    def __init__(
        self,
    ):
        self.content = [
            FakeParsedContent(),
        ]


class FakeParsedResponse:

    def __init__(
        self,
    ):
        self.output = [
            FakeMessageOutput(),
        ]


class FakeResponsesAPI:

    def __init__(
        self,
    ):
        self.received_model = None
        self.received_instructions = None
        self.received_input = None
        self.received_text_format = None
        self.received_tools = None
        self.received_tool_choice = None

    def parse(
        self,
        model,
        instructions,
        input,
        text_format,
        tools=None,
        tool_choice=None,
    ):
        self.received_model = model
        self.received_instructions = (
            instructions
        )
        self.received_input = input
        self.received_text_format = (
            text_format
        )
        self.received_tools = tools
        self.received_tool_choice = (
            tool_choice
        )

        return FakeParsedResponse()


    def stream(self, **kwargs):
        from contextlib import contextmanager
        from types import SimpleNamespace
        response = self.parse(**kwargs)

        class FakeStream:
            def __iter__(self):
                return iter([SimpleNamespace(type="response.mcp_call.in_progress", item_id="mcp_1", output_index=0), SimpleNamespace(type="response.mcp_call.completed", item_id="mcp_1", output_index=0)])

            def get_final_response(self):
                return response

        @contextmanager
        def manager():
            yield FakeStream()

        return manager()


class FakeOpenAI:

    def __init__(
        self,
    ):
        self.responses = FakeResponsesAPI()


class OpenAIClientTests(SimpleTestCase):

    def test_generate_uses_structured_output(
        self,
    ):
        sdk_client = FakeOpenAI()

        client = OpenAIClient(
            client=sdk_client,
            model="test-model",
        )

        result = client.generate(
            instructions=(
                "Analyse cette opportunité."
            ),
            context={
                "product": {
                    "name": (
                        "Support ordinateur portable"
                    ),
                },
                "score": "62.06",
                "reasons": [
                    "Baisse de prix de 12.06 %",
                ],
            },
        )

        self.assertEqual(
            sdk_client.responses.received_model,
            "test-model",
        )

        self.assertEqual(
            (
                sdk_client.responses
                .received_instructions
            ),
            "Analyse cette opportunité.",
        )

        self.assertIsNotNone(
            sdk_client.responses.received_input,
        )

        self.assertEqual(
            (
                sdk_client.responses
                .received_text_format
            ),
            OpportunityAIResponse,
        )

        self.assertIsNone(
            sdk_client.responses.received_tools,
        )

        self.assertIsNone(
            (
                sdk_client.responses
                .received_tool_choice
            ),
        )

        self.assertEqual(
            result,
            {
                "decision": "study",
                "merchant_summary": "",
                "commercial_name": "",
                "commercial_description": "",
                "category_path": [],
                "category_reason": "",
                "study_blockers": [],
                "summary": (
                    "Opportunité à étudier."
                ),
            },
        )

    def test_generate_can_require_web_search(
        self,
    ):
        sdk_client = FakeOpenAI()

        client = OpenAIClient(
            client=sdk_client,
            model="test-model",
        )

        client.generate(
            instructions=(
                "Recherche des catégories "
                "de produits prometteuses."
            ),
            context={
                "target_countries": [
                    "FR",
                    "BE",
                    "ES",
                ],
            },
            use_web_search=True,
        )

        self.assertEqual(
            sdk_client.responses.received_tools,
            [
                {
                    "type": "web_search",
                },
            ],
        )

        self.assertEqual(
            (
                sdk_client.responses
                .received_tool_choice
            ),
            "required",
        )

    def test_generate_accepts_multimodal_images(self):
        import json
        sdk_client = FakeOpenAI()
        client = OpenAIClient(client=sdk_client, model="test-model")
        context = {"candidate_id": "P1"}
        images = [{"label": "IMAGE 1 - Variante V1", "image_url": "data:image/png;base64,AAAA"}]
        result = client.generate(instructions="Analyse fonctionnelle", context=context, images=images)
        self.assertEqual(sdk_client.responses.received_input, [{"role": "user", "content": [{"type": "input_text", "text": json.dumps(context, ensure_ascii=False)}, {"type": "input_text", "text": images[0]["label"]}, {"type": "input_image", "image_url": images[0]["image_url"], "detail": "high"}]}])
        self.assertEqual(sdk_client.responses.received_text_format, OpportunityAIResponse)
        self.assertIsNone(sdk_client.responses.received_tools)
        self.assertEqual(result["decision"], "study")

    def test_generate_accepts_mcp_tools(self):
        sdk_client = FakeOpenAI()
        client = OpenAIClient(client=sdk_client, model="test-model")
        mcp = {"type": "mcp", "server_label": "cj", "server_url": "https://example.com/mcp/test", "allowed_tools": ["get_category_tree"], "require_approval": "never"}
        client.generate(instructions="Explore CJ", context={}, mcp_tools=[mcp])
        self.assertEqual(sdk_client.responses.received_tools, [mcp])
        self.assertEqual(sdk_client.responses.received_tool_choice, "required")

    def test_generate_combines_mcp_and_web_search(self):
        sdk_client = FakeOpenAI()
        client = OpenAIClient(client=sdk_client, model="test-model")
        mcp = {"type": "mcp", "server_label": "cj", "server_url": "https://example.com/mcp/test", "allowed_tools": ["get_category_tree"], "require_approval": "never"}
        client.generate(instructions="Explore CJ et le marche", context={}, mcp_tools=[mcp], use_web_search=True)
        self.assertEqual(sdk_client.responses.received_tools, [{"type": "web_search"}, mcp])
        self.assertEqual(sdk_client.responses.received_tool_choice, "required")

    def test_generate_records_usage(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        sdk_client = FakeOpenAI()
        client = OpenAIClient(client=sdk_client, model="test-model")
        response = FakeParsedResponse()
        response.usage = SimpleNamespace(input_tokens=1200, output_tokens=300, total_tokens=1500)
        response.output.extend([SimpleNamespace(type="mcp_call"), SimpleNamespace(type="mcp_call"), SimpleNamespace(type="web_search_call")])
        with patch.object(sdk_client.responses, "parse", return_value=response):
            client.generate(instructions="Explore CJ", context={})
        self.assertEqual(client.last_usage, {"input_tokens": 1200, "output_tokens": 300, "total_tokens": 1500, "mcp_calls": 2, "web_search_calls": 1})

    def test_generate_records_mcp_events(self):
        from datetime import datetime
        client = OpenAIClient(client=FakeOpenAI(), model="test-model")
        client.generate(instructions="Explore CJ", context={}, mcp_tools=[{"type": "mcp"}])
        events = client.last_mcp_events
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0]["type"], "response.mcp_call.in_progress")
        self.assertEqual(events[1]["type"], "response.mcp_call.completed")
        self.assertEqual(events[0]["item_id"], events[1]["item_id"])
        self.assertGreaterEqual(events[1]["elapsed_seconds"], events[0]["elapsed_seconds"])
        for event in events:
            self.assertIsNotNone(datetime.fromisoformat(event["timestamp"]).tzinfo)
