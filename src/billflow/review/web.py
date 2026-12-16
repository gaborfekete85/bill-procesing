"""The review page: a person corrects, approves or rejects each bill. Nothing is paid here."""

from collections.abc import Awaitable, Callable
from html import escape
from urllib.parse import parse_qsl

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from billflow.extraction.schema import Bill, Source, StoredBill
from billflow.logs import event
from billflow.storage.db import BillRepository
from billflow.telemetry import span

FIELDS = (*Bill.model_fields, "creditor")


def _values(bill: StoredBill) -> dict[str, str]:
    data = bill.model_dump(include=set(FIELDS))
    return {name: "" if data[name] is None else str(data[name]) for name in FIELDS}


def _page(title: str, body: str) -> HTMLResponse:
    return HTMLResponse(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title>'
        "<style>body{font-family:sans-serif;max-width:60rem;margin:2rem auto}"
        "label{display:block;margin:.3rem 0}label span{display:inline-block;width:12rem}"
        "input{width:24rem}fieldset{margin-bottom:1rem}td,th{border:1px solid #ccc;padding:.3rem}"
        "</style></head><body>"
        f'<nav><a href="/">Review queue</a> | <a href="/payables">Payables</a></nav>'
        f"<h1>{title}</h1>{body}</body></html>"
    )


def _review_form(bill_id: int, bill: StoredBill) -> str:
    inputs = "".join(
        f"<label><span>{name.replace('_', ' ')} {bill.sources.get(name, '')}</span>"
        f'<input name="{name}" value="{escape(value)}"></label>'
        for name, value in _values(bill).items()
    )
    return (
        f'<form method="post" action="/bills/{bill_id}/approve"><fieldset>'
        # Enter in a field would press the first button: a disabled one stops a half-edited approve.
        f"<legend>Bill {bill_id}</legend><button disabled hidden></button>"
        f"{inputs}<button>Approve</button> "
        f'<button formaction="/bills/{bill_id}/reject" formnovalidate>Reject</button>'
        "</fieldset></form>"
    )


def _corrected(bill: StoredBill, form: dict[str, str]) -> StoredBill:
    """The bill as the reviewer submitted it; each changed field is marked as theirs."""
    before = _values(bill)
    changed: dict[str, Source] = {
        name: "human" for name in FIELDS if form.get(name, "") != before[name]
    }
    values: dict[str, object] = {name: form[name] for name in FIELDS if name in form}
    values["creditor"] = form.get("creditor") or None
    return StoredBill.model_validate(values | {"sources": bill.sources | changed})


def create_app(repository: BillRepository) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def same_origin(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """Another website open in the reviewer's browser must not be able to post a decision."""
        origin = request.headers.get("origin")
        if request.method == "POST" and origin not in (None, f"http://{request.headers['host']}"):
            return Response("Cross-site request refused", status_code=403)
        return await call_next(request)

    # A foreign host name that resolves to this machine is refused as well.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    def waiting(bill_id: int) -> StoredBill:
        bill = repository.bills_with_status("review").get(bill_id)
        if bill is None:
            raise HTTPException(409, "This bill is not awaiting review")
        return bill

    @app.get("/")
    def review_queue() -> HTMLResponse:
        bills = repository.bills_with_status("review")
        forms = "".join(_review_form(bill_id, bill) for bill_id, bill in bills.items())
        return _page("Bills awaiting review", forms or "<p>Nothing to review.</p>")

    @app.get("/payables")
    def payables() -> HTMLResponse:
        head = "".join(f"<th>{name.replace('_', ' ')}</th>" for name in FIELDS)
        rows = "".join(
            "<tr>" + "".join(f"<td>{escape(v)}</td>" for v in _values(bill).values()) + "</tr>"
            for bill in repository.bills_with_status("approved").values()
        )
        return _page("Payables", f"<table><tr>{head}</tr>{rows}</table>")

    @app.post("/bills/{bill_id}/approve")
    async def approve(bill_id: int, request: Request) -> Response:
        form = dict(parse_qsl((await request.body()).decode(), keep_blank_values=True))
        try:
            bill = _corrected(waiting(bill_id), form)
        except ValidationError as error:
            wrong = ", ".join(str(item["loc"][0]) for item in error.errors())
            raise HTTPException(422, f"Cannot read: {wrong}. Go back and correct it.") from None
        with span("bill.approve"):
            if not repository.approve(bill_id, bill):
                raise HTTPException(409, "This bill is not awaiting review")
            changed = [name for name in FIELDS if bill.sources.get(name) == "human"]
            event("bill.approved", bill_id=bill_id, changed=changed)
        return RedirectResponse("/", status_code=303)

    @app.post("/bills/{bill_id}/reject")
    def reject(bill_id: int) -> Response:
        with span("bill.reject"):
            if not repository.reject(bill_id):
                raise HTTPException(409, "This bill is not awaiting review")
            event("bill.rejected", bill_id=bill_id)
        return RedirectResponse("/", status_code=303)

    return app
