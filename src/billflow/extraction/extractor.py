"""The extractor interface. Add a model by implementing it; the graph does not change."""

from typing import Protocol

from billflow.extraction.schema import Bill


class Extractor(Protocol):
    def extract(self, text: str) -> Bill: ...
