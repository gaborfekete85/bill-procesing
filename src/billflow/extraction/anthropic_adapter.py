"""The hosted-model adapter: Claude fills the requested schema through structured output."""

import anthropic
from opentelemetry.trace import SpanKind
from pydantic import BaseModel

from billflow.telemetry import semconv, span

MODEL = "claude-opus-5-5"
PROMPT = (
    "Extract the payment data of the bill in this email. Write the IBAN and the payment "
    "reference without spaces, and the currency as its ISO 4217 code."
)
CLASSIFY_MODEL = "claude-haiku-5-5"
CLASSIFY_PROMPT = (
    "Classify this email and its attachments. bill: asks to pay for something for the first "
    "time. payment_reminder: chases a bill that is still unpaid. receipt: confirms a payment "
    "already made. credit_note: credits money back to the recipient. not_a_bill: anything else, "
    "such as a newsletter. Give the language it is written in."
)


class AnthropicExtractor:
    def __init__(
        self, client: anthropic.Anthropic, model: str = MODEL, prompt: str = PROMPT
    ) -> None:
        self._client = client
        self._model = model
        self._prompt = prompt

    def extract[T: BaseModel](self, text: str, schema: type[T]) -> T:
        request = {
            semconv.OPERATION_NAME: "chat",
            semconv.PROVIDER_NAME: "anthropic",
            semconv.REQUEST_MODEL: self._model,
        }
        # No prompt or completion goes on the span: both quote the bill.
        with span(f"chat {self._model}", SpanKind.CLIENT, request) as call:
            response = self._client.messages.parse(
                model=self._model,
                max_tokens=16000,
                system=self._prompt,
                messages=[{"role": "user", "content": text}],
                output_format=schema,
            )
            call.set_attribute(semconv.INPUT_TOKENS, response.usage.input_tokens)
            call.set_attribute(semconv.OUTPUT_TOKENS, response.usage.output_tokens)
            if response.stop_reason:
                call.set_attribute(semconv.FINISH_REASONS, [response.stop_reason])
            if response.parsed_output is None:
                raise RuntimeError(
                    f"no structured output from the model (stop: {response.stop_reason})"
                )
            return response.parsed_output
