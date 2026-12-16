"""The fixed workflow: load, extract, save. The graph only wires the nodes."""

from functools import partial
from pathlib import Path

from langgraph.graph import END, START, StateGraph

from billflow.extraction.extractor import Extractor
from billflow.extraction.schema import Bill
from billflow.storage.db import BillRepository
from billflow.workflow import nodes


def process_email(path: Path, extractor: Extractor, repository: BillRepository) -> Bill:
    graph = StateGraph(nodes.State)
    graph.add_node("load", nodes.load)
    graph.add_node("extract", partial(nodes.extract, extractor=extractor))
    graph.add_node("save", partial(nodes.save, repository=repository))
    graph.add_edge(START, "load")
    graph.add_edge("load", "extract")
    graph.add_edge("extract", "save")
    graph.add_edge("save", END)
    bill: Bill = graph.compile().invoke({"path": path})["bill"]
    return bill
