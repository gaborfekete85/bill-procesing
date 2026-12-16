"""The hosted-model adapter: Claude fills the Bill schema through structured output."""

import anthropic

from billflow.extraction.schema import Bill

MODEL = "claude-opus-5-5"
PROMPT = (
    "Extract the payment data of the bill in this email. Write the IBAN and the payment "
    "reference without spaces, and the currency as its ISO 4217 code."
)


class AnthropicExtractor:
    def __init__(self, client: anthropic.Anthropic) -> None:
        self._client = client

    def extract(self, text: str) -> Bill:
        response = self._client.messages.parse(
            model=MODEL,
            max_tokens=16000,
            system=PROMPT,
            messages=[{"role": "user", "content": text}],
            output_format=Bill,
        )
        if response.parsed_output is None:
            raise RuntimeError(f"no bill in the model output (stop: {response.stop_reason})")
        return response.parsed_output
