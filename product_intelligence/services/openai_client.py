import json
from typing import Literal

from pydantic import BaseModel, Field


class StudyBlocker(BaseModel):
    category: Literal["comparable_prices", "demand", "competition", "logistics", "other"] = "other"
    blocker: str
    research_action: str
    resolution_criterion: str


class OpportunityAIResponse(BaseModel):
    decision: Literal[
        "study",
        "recommend",
        "reject",
    ]

    summary: str
    merchant_summary: str = ""
    commercial_name: str = ""
    commercial_description: str = ""
    category_path: list[str] = Field(default_factory=list)
    category_reason: str = ""
    study_blockers: list[StudyBlocker] = []


class OpenAIClient:

    def __init__(
        self,
        client,
        model,
    ):
        self.client = client
        self.model = model
        self.last_usage = None
        self.last_mcp_calls = []
        self.last_mcp_events = []

    def generate(
        self,
        instructions,
        context,
        response_model=OpportunityAIResponse,
        use_web_search=False,
        images=None,
        mcp_tools=None, max_output_tokens=None, max_tool_calls=None, timeout=None,
    ):
        self.last_usage = None
        self.last_mcp_calls = []
        self.last_mcp_events = []

        request_options = {
            "model": self.model,
            "instructions": instructions,
            "input": json.dumps(
                context,
                ensure_ascii=False,
                default=str,
            ),
            "text_format": response_model,
        }

        if images:
            content = [{"type": "input_text", "text": request_options["input"]}]
            for item in images:
                content.append({"type": "input_text", "text": item["label"]})
                content.append({"type": "input_image", "image_url": item["image_url"], "detail": "high"})
            request_options["input"] = [{"role": "user", "content": content}]

        if use_web_search:
            request_options["tools"] = [
                {
                    "type": "web_search",
                },
            ]

            request_options["tool_choice"] = (
                "required"
            )

        if mcp_tools:
            request_options.setdefault("tools", []).extend(mcp_tools)
            request_options["tool_choice"] = "required"

        for key, value in (("max_output_tokens", max_output_tokens), ("max_tool_calls", max_tool_calls), ("timeout", timeout)):
            if value is not None:
                request_options[key] = value

        if mcp_tools:
            from datetime import datetime
            from time import monotonic
            started = monotonic()
            with self.client.responses.stream(**request_options) as stream:
                for event in stream:
                    if event.type.startswith("response.mcp_"):
                        self.last_mcp_events.append({"timestamp": datetime.now().astimezone().isoformat(timespec="milliseconds"), "elapsed_seconds": round(monotonic()-started, 3), "type": event.type, "item_id": getattr(event, "item_id", None), "output_index": getattr(event, "output_index", None)})
                response = stream.get_final_response()
        else:
            response = self.client.responses.parse(
                **request_options
            )

        usage = getattr(response, "usage", None)
        self.last_usage = {
            "input_tokens": getattr(usage, "input_tokens", None),
            "output_tokens": getattr(usage, "output_tokens", None),
            "total_tokens": getattr(usage, "total_tokens", None),
            "mcp_calls": sum(o.type == "mcp_call" for o in response.output),
            "web_search_calls": sum(o.type == "web_search_call" for o in response.output),
        }

        self.last_mcp_calls = [{"name": getattr(o, "name", None), "arguments": getattr(o, "arguments", None), "error": getattr(o, "error", None), "status": getattr(o, "status", None)} for o in response.output if o.type == "mcp_call"]

        for output in response.output:
            if output.type != "message":
                continue

            for item in output.content:
                if item.type != "output_text":
                    continue

                if item.parsed is None:
                    continue

                return item.parsed.model_dump()

        raise ValueError(
            (
                "La réponse IA structurée "
                "est introuvable."
            )
        )