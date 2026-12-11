"""Render an inventory triage queue as Markdown."""

from html import escape


def markdown(rows):
    lines = ["# Local lab inventory review", "",
             "Priority reflects declared lab metadata. Confirm service identity and actual reachability.",
             "", "| Priority | Endpoint | Status | Next validation |", "| --- | --- | --- | --- |"]
    order = {"high": 0, "medium": 1, "low": 2, "none": 3}
    for row in sorted(rows, key=lambda item: order[item["priority"]]):
        endpoint = f'{row["address"]} / {row["transport"]} / {row["port"]}'
        lines.append(f'| {row["priority"]} | {endpoint} | {row["status"]} | '
                     f'{escape(row["recommendation"]) or "—"} |')
    return "\n".join(lines)
