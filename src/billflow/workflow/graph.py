"""The workflow: load, classify, then extract and save what asks for payment. Wiring only."""

from functools import partial
from pathlib import Path

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import Message, StoredBill
from billflow.storage.db import BillRepository
from billflow.telemetry import span
from billflow.workflow import nodes


def build_graph(
    extractor: Extractor, repository: BillRepository, classifier: Extractor
) -> CompiledStateGraph[nodes.State]:
    graph = StateGraph(nodes.State)
    graph.add_node("load", nodes.load)
    graph.add_node(
        "classify", partial(nodes.classify, classifier=classifier, repository=repository)
    )
    graph.add_node("decode_qr", nodes.decode_qr)
    graph.add_node("extract", partial(nodes.extract, extractor=extractor))
    graph.add_node("save", partial(nodes.save, repository=repository))
    graph.add_edge(START, "load")
    graph.add_edge("load", "classify")
    graph.add_conditional_edges("classify", nodes.route, {"payable": "decode_qr", "closed": END})
    graph.add_edge("decode_qr", "extract")
    graph.add_edge("extract", "save")
    graph.add_edge("save", END)
    return graph.compile()


def process_email(
    path: Path, extractor: Extractor, repository: BillRepository, classifier: Extractor
) -> StoredBill | Message:
    """The stored bill, or the closed message when it did not ask for payment."""
    graph = build_graph(extractor, repository, classifier)
    with span("process.message"):  # the root of this message's trace
        state = graph.invoke({"path": path})
    result: StoredBill | Message = state.get("bill") or state["message"]
    return result
