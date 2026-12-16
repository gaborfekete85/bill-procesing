"""Classification and routing. The stub answers with the label named in the fixture's file name;
only the live test asks a real model (BILLFLOW_LIVE=1 and LLM_API_KEY, skipped by default)."""

import json
import os
from pathlib import Path
from typing import get_args

import anthropic
import httpx2
import pytest
from conftest import MemoryRepository, StubClassifier, StubExtractor

from billflow import cli
from billflow.extraction import schema
from billflow.workflow import graph

FIXTURES = sorted((Path(__file__).parent / "fixtures" / "messages").glob("*.eml"))
LABELS = {"bill", "payment_reminder", "receipt", "credit_note", "not_a_bill"}
LANGUAGES = {"de", "fr", "it", "en"}
PAYABLE = {"bill", "payment_reminder"}


def expected(path: Path) -> tuple[str, str]:
    label, language = path.stem.split("-")
    return label, language


def test_fixtures_cover_every_label_and_language() -> None:
    assert {expected(path)[0] for path in FIXTURES} == LABELS
    assert {expected(path)[1] for path in FIXTURES} == LANGUAGES


@pytest.mark.parametrize("path", FIXTURES, ids=lambda path: path.stem)
def test_only_what_asks_for_payment_reaches_extraction(
    path: Path, extractor: StubExtractor, repository: MemoryRepository
) -> None:
    label, language = expected(path)
    classifier = StubClassifier(label, language)
    graph.process_email(path, extractor, repository, classifier)

    [message] = repository.messages
    assert (message.label, message.language) == (label, language)
    assert message.sender == "sender@example.com" and message.subject
    assert classifier.texts[0].startswith(f"Subject: {message.subject}\n")
    assert len(extractor.texts) == len(repository.bills) == (1 if label in PAYABLE else 0)


def test_messages_list_shows_every_message_and_bills_list_only_bills(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    extractor: StubExtractor,
    repository: MemoryRepository,
) -> None:
    monkeypatch.setattr(cli, "open_repository", lambda: repository)
    monkeypatch.setattr(cli, "open_extractor", lambda: extractor)
    for path in FIXTURES:
        if path.stem in ("bill-de", "receipt-it", "not_a_bill-de"):
            monkeypatch.setattr(cli, "open_classifier", lambda p=path: StubClassifier(*expected(p)))
            assert cli.main(["process", str(path)]) == 0
    assert "Closed message: receipt (it)" in capsys.readouterr().out

    assert cli.main(["messages", "list"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "bill | de | sender@example.com | Ihre Stromrechnung",
        "not_a_bill | de | sender@example.com | Unser Newsletter im Dezember",
        "receipt | it | sender@example.com | Ricevuta di pagamento",
    ]
    assert cli.main(["bills", "list"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 1


def test_classification_is_structured_output_from_the_configured_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[dict[str, object]] = []

    def reply(request: httpx2.Request) -> httpx2.Response:
        sent.append(json.loads(request.content))
        return httpx2.Response(
            200,
            json={
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": "some-small-model",
                "content": [{"type": "text", "text": '{"label":"receipt","language":"fr"}'}],
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1, "output_tokens": 1},
            },
        )

    real_client = anthropic.Anthropic
    http = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(reply))
    monkeypatch.setattr(
        anthropic, "Anthropic", lambda **kwargs: real_client(http_client=http, **kwargs)
    )
    monkeypatch.setenv("LLM_API_KEY", "test")
    monkeypatch.setenv("CLASSIFY_MODEL", "some-small-model")
    answer = cli.open_classifier().extract("text", schema.Classification)

    assert (answer.label, answer.language) == ("receipt", "fr")
    assert sent[0]["model"] == "some-small-model"
    properties = json.loads(json.dumps(sent[0]))["output_config"]["format"]["schema"]["properties"]
    assert set(properties["label"]["enum"]) == LABELS == set(get_args(schema.Label))
    assert set(properties["language"]["enum"]) == LANGUAGES

    monkeypatch.delenv("CLASSIFY_MODEL")
    cli.open_classifier().extract("text", schema.Classification)
    cli.open_extractor().extract("text", schema.Classification)
    assert sent[1]["model"] == "claude-haiku-5-5"
    assert sent[2]["model"] == "claude-opus-5-5"
    assert sent[1]["system"] != sent[2]["system"]


def test_readme_diagram_is_the_graph_with_its_conditional_edge(
    classifier: StubClassifier, extractor: StubExtractor, repository: MemoryRepository
) -> None:
    drawn = graph.build_graph(extractor, repository, classifier).get_graph()
    edges = {(e.source, e.target) for e in drawn.edges if e.conditional}
    assert edges == {("classify", "decode_qr"), ("classify", "__end__")}
    readme = (Path(__file__).parent.parent / "README.md").read_text()
    assert f"```mermaid\n{drawn.draw_mermaid()}```" in readme


@pytest.mark.skipif(os.environ.get("BILLFLOW_LIVE") != "1", reason="live model test")
@pytest.mark.parametrize("path", FIXTURES, ids=lambda path: path.stem)
def test_live_classifier_labels_each_fixture(
    path: Path, extractor: StubExtractor, repository: MemoryRepository
) -> None:
    graph.process_email(path, extractor, repository, cli.open_classifier())
    [message] = repository.messages
    assert (message.label, message.language) == expected(path)
