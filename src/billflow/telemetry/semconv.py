"""The GenAI attribute names, in one place: the conventions are still at Development status."""

OPERATION_NAME = "gen_ai.operation.name"
PROVIDER_NAME = "gen_ai.provider.name"
REQUEST_MODEL = "gen_ai.request.model"
INPUT_TOKENS = "gen_ai.usage.input_tokens"
OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
FINISH_REASONS = "gen_ai.response.finish_reasons"
COST_USD = "gen_ai.usage.cost"  # not in the conventions; Langfuse reads it as the cost
