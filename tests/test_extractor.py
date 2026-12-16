"""The hosted-model adapter against a fake HTTP transport: no real model is called."""

import json
from datetime import date
from decimal import Decimal

import anthropic
import httpx2
from conftest import SAMPLE_BILL

from billflow.extraction.anthropic_adapter import AnthropicExtractor
from billflow.extraction.schema import Bill


def test_model_output_parses_into_a_typed_bill() -> None:
    requests: list[str] = []

    def reply(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.content.decode())
        answer = json.dumps(SAMPLE_BILL.model_dump(mode="json"))
        return httpx2.Response(
            200,
            json={
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": "claude-opus-5-5",
                "content": [{"type": "text", "text": answer}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    http = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(reply))
    client = anthropic.Anthropic(api_key="test", http_client=http)
    bill = AnthropicExtractor(client).extract("text", Bill)

    assert bill == SAMPLE_BILL
    assert isinstance(bill.issue_date, date) and isinstance(bill.due_date, date)
    assert isinstance(bill.amount, Decimal)
    sent = json.loads(requests[0])
    assert sent["messages"] == [{"role": "user", "content": "text"}]
    schema = sent["output_config"]["format"]["schema"]
    assert set(schema["required"]) == set(type(SAMPLE_BILL).model_fields)
