"""The extractor interface. Add a model by implementing it; the graph does not change."""

from typing import Protocol

from pydantic import BaseModel


class Extractor(Protocol):
    def extract[T: BaseModel](self, text: str, schema: type[T]) -> T:
        """Fill the fields of `schema` from the text."""
        ...
