"""File the BillFlow tickets as GitHub issues, in order, and put each card in Backlog.

Ticket NN is meant to become issue #NN, because every "## Blocked by" line names an issue
number. If the repo already has issues or pull requests, the numbers shift; the script then
rewrites the Blocked by references with that offset and checks every created number.

Usage (from the repo root):
    uv run python scripts/file_tickets.py            # dry run: checks and prints the plan
    uv run python scripts/file_tickets.py --create   # creates labels, issues and Backlog cards

Needs the GitHub CLI (`gh`) logged in. Uses `g-stack ticket check` and `g-stack card move`
when the g-stack CLI is installed. Safe to re-run: tickets already filed are skipped.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

TICKETS = Path(__file__).resolve().parent.parent / "tickets"
LABEL_COLORS = {"feature": "1d76db", "money": "d93f0b", "auth": "b60205", "schema": "5319e7"}
_LABELS_RE = re.compile(r"<!-- billflow-ticket: (\d\d) · labels: ([a-z,-]+) -->")
_DEP_RE = re.compile(r"^- #(\d+) — ", re.MULTILINE)


@dataclass(frozen=True)
class Ticket:
    num: int
    path: Path
    title: str
    body: str
    labels: tuple[str, ...]


def load_tickets() -> list[Ticket]:
    tickets = []
    for path in sorted(TICKETS.glob("[0-9][0-9]-*.md")):
        first, _, body = path.read_text(encoding="utf-8").partition("\n")
        match = _LABELS_RE.search(body)
        if not first.startswith("# ") or match is None:
            sys.exit(f"{path.name}: missing '# title' line or labels marker")
        tickets.append(
            Ticket(
                num=int(match.group(1)),
                path=path,
                title=first[2:].strip(),
                body=body.lstrip("\n"),
                labels=tuple(match.group(2).split(",")),
            )
        )
    numbers = [t.num for t in tickets]
    if numbers != list(range(1, len(tickets) + 1)):
        sys.exit(f"tickets must be numbered 01..NN without gaps, found {numbers}")
    return tickets


def run(*args: str) -> str:
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"command failed: {' '.join(args)}\n{result.stderr.strip()}")
    return result.stdout.strip()


def check_tickets(tickets: list[Ticket]) -> None:
    if shutil.which("g-stack") is None:
        print("g-stack CLI not found: skipping `g-stack ticket check`")
        return
    for ticket in tickets:
        result = subprocess.run(
            ["g-stack", "ticket", "check", str(ticket.path)], capture_output=True, text=True
        )
        if result.returncode != 0:
            sys.exit(f"{ticket.path.name} fails `g-stack ticket check`:\n{result.stdout}")
    print(f"g-stack ticket check: all {len(tickets)} tickets pass")


def existing_issues(repo: str) -> tuple[int, dict[str, int]]:
    """Returns the highest issue or PR number so far, and issue numbers by title."""
    raw = run("gh", "api", f"repos/{repo}/issues?state=all&per_page=100", "--paginate")
    items = [item for page in raw.splitlines() for item in json.loads(page)] if raw else []
    highest = max((item["number"] for item in items), default=0)
    by_title = {item["title"]: item["number"] for item in items if "pull_request" not in item}
    return highest, by_title


def ensure_labels(repo: str) -> None:
    have = {
        item["name"]
        for item in json.loads(run("gh", "label", "list", "-R", repo, "--json", "name"))
    }
    for name, color in LABEL_COLORS.items():
        if name not in have:
            run("gh", "label", "create", name, "-R", repo, "--color", color)
            print(f"created label {name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--create", action="store_true", help="create issues (default: dry run)")
    args = parser.parse_args()

    tickets = load_tickets()
    check_tickets(tickets)
    repo = run("gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner")
    highest, by_title = existing_issues(repo)

    filed = [t for t in tickets if t.title in by_title]
    offset = by_title[filed[0].title] - filed[0].num if filed else highest
    for ticket in filed:
        if by_title[ticket.title] != ticket.num + offset:
            sys.exit(
                f"{ticket.title!r} is #{by_title[ticket.title]}, expected #{ticket.num + offset}"
            )
    if not filed and offset:
        print(f"note: {repo} already has #{highest}; ticket NN becomes #NN+{offset}")

    print(f"{'ticket':<7}{'issue':<7}{'labels':<16}title")
    for ticket in tickets:
        state = "filed" if ticket in filed else ""
        labels = ",".join(ticket.labels)
        print(f"{ticket.num:02d}{'':<5}#{ticket.num + offset:<6}{labels:<16}{ticket.title} {state}")
    if not args.create:
        print("\nDry run: nothing created. Re-run with --create to file the issues.")
        return 0

    ensure_labels(repo)
    gstack = shutil.which("g-stack") is not None
    for ticket in tickets:
        if ticket in filed:
            continue
        body = _DEP_RE.sub(lambda m: f"- #{int(m.group(1)) + offset} — ", ticket.body)
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tmp:
            tmp.write(body)
        label_args = [arg for label in ticket.labels for arg in ("--label", label)]
        url = run("gh", "issue", "create", "-R", repo, "--title", ticket.title,
                  "--body-file", tmp.name, *label_args)  # fmt: skip
        Path(tmp.name).unlink()
        number = int(url.rstrip("/").rsplit("/", 1)[-1])
        if number != ticket.num + offset:
            sys.exit(
                f"{ticket.title!r} became #{number}, expected #{ticket.num + offset}; stopping"
            )
        if gstack:
            run("g-stack", "card", "move", str(number), "Backlog", "--if-board")
        print(f"#{number} {ticket.title}")
    print("\nDone. Next: /gs-lint, then move the cards you want to build to Ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
