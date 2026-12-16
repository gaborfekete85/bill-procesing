"""The fixed workflow: load, decode the QR code, extract, save. The graph only wires the nodes."""

from functools import partial
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import StoredBill
from billflow.storage.db import BillRepository
from billflow.workflow import nodes


def process_email(path: Path, extractor: Extractor, repository: BillRepository) -> StoredBill:
    graph = StateGraph(nodes.State)
    graph.add_node("load", nodes.load)
    graph.add_node("decode_qr", nodes.decode_qr)
    graph.add_node("extract", partial(nodes.extract, extractor=extractor))
    graph.add_node("save", partial(nodes.save, repository=repository))
    graph.add_edge(START, "load")
    graph.add_edge("load", "decode_qr")
    graph.add_edge("decode_qr", "extract")
    graph.add_edge("extract", "save")
    graph.add_edge("save", END)
    bill: StoredBill = graph.compile().invoke({"path": path})["bill"]
    return bill
