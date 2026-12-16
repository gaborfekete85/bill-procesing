"""Named JSON log events on stderr. Every value is redacted before it is written."""

import hashlib
import json
import logging
import re
from datetime import UTC, datetime

from billflow import telemetry

_logger = logging.getLogger("billflow")

_SENSITIVE = re.compile(
    r"(?P<email>[^\s@<>\",;:()\[\]]+@[\w-]+(?:\.[\w-]+)*)"
    # An IBAN, written together or in groups of four with any spacing between them.
    r"|(?<![A-Za-z0-9])[A-Za-z]{2}\d{2}"
    r"(?:[\s.-]{0,3}[A-Za-z0-9]{4}){2,7}(?:[\s.-]{0,3}[A-Za-z0-9]{1,3})?(?![A-Za-z0-9])"
)


def _mask(match: re.Match[str]) -> str:
    if email := match["email"]:
        return f"email:{hashlib.sha256(email.lower().encode()).hexdigest()[:12]}"
    return "****" + re.sub(r"[\s.-]", "", match[0])[-4:]


def _redacted(value: object) -> object:
    if value is None or isinstance(value, int | float):
        return value
    if isinstance(value, list):
        return [_redacted(item) for item in value]
    return _SENSITIVE.sub(_mask, str(value))


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        fields: dict[str, object] = getattr(record, "fields", {})
        return json.dumps(
            {
                "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
                "level": record.levelname.lower(),
                "service": "billflow",
                "event": record.getMessage(),
                **telemetry.trace_ids(),
            }
            | {name: _redacted(value) for name, value in fields.items()}
        )


class CollectorHandler(logging.Handler):
    """Send the same redacted line to the Collector."""

    def emit(self, record: logging.LogRecord) -> None:
        telemetry.send_log(self.format(record), record.levelname)


def configure(level: str) -> None:
    """Only BillFlow's own logger: libraries at debug level would log whole requests."""
    _logger.handlers = [logging.StreamHandler(), CollectorHandler()]
    for handler in _logger.handlers:
        handler.setFormatter(JsonFormatter())
    _logger.setLevel(level.upper())
    _logger.propagate = False


def event(name: str, level: int = logging.INFO, **fields: object) -> None:
    _logger.log(level, name, extra={"fields": fields})
