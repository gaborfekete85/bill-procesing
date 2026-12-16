"""Each node on its own with a stubbed model, then the whole graph on the fixture email."""

from conftest import SAMPLE_BILL, SAMPLE_EML, MemoryRepository, StubExtractor

from billflow.workflow import nodes
from billflow.workflow.graph import process_email


def test_load_reads_the_body_and_the_pdf_text() -> None:
    text = nodes.load({"path": SAMPLE_EML})["text"]
    assert "please find your December bill attached" in text
    assert "Amount due: CHF 184.35" in text
    assert "IBAN: CH93 0076 2011 6238 5295 7" in text


def test_extract_sends_the_text_to_the_model(extractor: StubExtractor) -> None:
    assert nodes.extract({"text": "a bill"}, extractor) == {"bill": SAMPLE_BILL}
    assert extractor.texts == ["a bill"]


def test_save_stores_the_bill(repository: MemoryRepository) -> None:
    nodes.save({"bill": SAMPLE_BILL}, repository)
    assert repository.bills == [SAMPLE_BILL]


def test_graph_loads_extracts_and_saves_one_bill(
    extractor: StubExtractor, repository: MemoryRepository
) -> None:
    assert process_email(SAMPLE_EML, extractor, repository) == SAMPLE_BILL
    assert repository.bills == [SAMPLE_BILL]
    [sent] = extractor.texts
    assert "Amount due: CHF 184.35" in sent
