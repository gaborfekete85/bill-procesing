"""The hosted-model adapter: Claude fills the requested schema through structured output."""

import anthropic
from pydantic import BaseModel

MODEL = "claude-opus-5-5"
PROMPT = (
    "Extract the payment data of the bill in this email. Write the IBAN and the payment "
    "reference without spaces, and the currency as its ISO 4217 code."
)


class AnthropicExtractor:
    def __init__(self, client: anthropic.Anthropic) -> None:
        self._client = client

    def extract[T: BaseModel](self, text: str, schema: type[T]) -> T:
        response = self._client.messages.parse(
            model=MODEL,
            max_tokens=16000,
            system=PROMPT,
            messages=[{"role": "user", "content": text}],
            output_format=schema,
        )
        if response.parsed_output is None:
            raise RuntimeError(f"no bill in the model output (stop: {response.stop_reason})")
        return response.parsed_output
