"""Downloads of one run: a web page to read or print, and a CSV for a spreadsheet.

Questions and answers are untrusted text. The page escapes every value and forbids scripts.
The CSV defuses values that a spreadsheet would run as a formula.
"""

import csv
import io
import json
import re
from collections.abc import Sequence
from html import escape
from typing import Any

from evalforge.runs.models import Run
from evalforge.runs.pricing import PRICES_AS_OF
from evalforge.runs.schemas import ResultOut
from evalforge.runs.scoring import accepted_answers
from evalforge.runs.summary import Summary, summarise

SCORER_LABEL = {"exact_match": "exact match", "contains": "contains", "llm_judge": "LLM judge"}


def filename(run_name: str, extension: str) -> str:
    """A run name can hold anything, but a header only safely takes plain characters."""
    slug = re.sub(r"[^a-z0-9]+", "-", run_name.lower()).strip("-")[:60].rstrip("-")
    return f"evalforge-{slug or 'run'}.{extension}"


def _input_text(value: dict[str, Any]) -> str:
    def text(v: Any) -> str:
        return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)

    if len(value) == 1:
        return text(next(iter(value.values())))
    return "\n".join(f"{name}: {text(v)}" for name, v in value.items())


def _verdict(result: ResultOut) -> str:
    if result.status == "failed":
        return "error"
    if result.status == "pending":
        return "pending"
    return _pass_fail(result.passed) or "unscored"


def _pass_fail(passed: bool | None) -> str:
    return "" if passed is None else "pass" if passed else "fail"


# --- CSV ---

_COLUMNS = [
    "item",
    "input",
    "expected",
    "output",
    "verdict",
    "judge_reason",
    "human_verdict",
    "human_note",
    "error",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "judge_input_tokens",
    "judge_output_tokens",
    "cost_usd",
]


def _safe_cell(text: str) -> str:
    """An answer like '=HYPERLINK(...)' would run when the file is opened in Excel."""
    risky = text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r"))
    return f"'{text}" if risky else text


def csv_report(results: Sequence[ResultOut]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(_COLUMNS)
    for r in results:
        texts = [
            _input_text(r.input),
            " or ".join(accepted_answers(r.expected)),
            r.output or "",
            _verdict(r),
            r.judge_reason or "",
            _pass_fail(r.human_passed),
            r.human_note or "",
            r.error or "",
        ]
        cost = None if r.cost_usd is None else f"{r.cost_usd:.8f}"
        writer.writerow(
            [
                r.position + 1,
                *(_safe_cell(text) for text in texts),
                r.latency_ms,
                r.input_tokens,
                r.output_tokens,
                r.judge_input_tokens,
                r.judge_output_tokens,
                cost,
            ]
        )
    return "\ufeff" + out.getvalue()  # the mark that makes Excel read it as UTF-8


# --- HTML ---

_STYLE = """
body{font:15px/1.5 system-ui,sans-serif;color:#1a212b;max-width:64rem;margin:2.5rem auto;
padding:0 1.25rem}
h1{margin:0 0 .25rem;font-size:1.6rem}h2{font-size:1.1rem;margin:2rem 0 .5rem}
.meta,small{color:#5a6472}.cards{display:flex;flex-wrap:wrap;gap:.75rem;margin:1.5rem 0}
.card{border:1px solid #d9dee5;border-radius:.5rem;padding:.6rem .9rem;min-width:8rem;flex:1}
.card b{display:block;font-size:1.35rem}.card small{display:block}
table{border-collapse:collapse;width:100%;font-size:.85rem}
th,td{border-bottom:1px solid #d9dee5;padding:.5rem;text-align:left;vertical-align:top;
overflow-wrap:anywhere}
th{color:#5a6472;font-weight:600}td.text{white-space:pre-wrap}tr{break-inside:avoid}
.pass{color:#0b7a4b;font-weight:600}.fail,.error{color:#b3203f;font-weight:600}
pre{white-space:pre-wrap;background:#f4f6f8;padding:.75rem;border-radius:.5rem}
.reason{color:#5a6472;font-style:italic;margin-top:.35rem}
"""


def _card(label: str, value: str, sub: str = "") -> str:
    return (
        f'<div class="card"><small>{escape(label)}</small><b>{escape(value)}</b>'
        f"<small>{escape(sub)}</small></div>"
    )


def money(usd: float) -> str:
    """Runs often cost a fraction of a cent, and "$0.00" would look like free."""
    if usd == 0:
        return "$0"
    return f"${usd:.2f}" if usd >= 1 else f"${usd:.4f}" if usd >= 0.0001 else "<$0.0001"


def _cards(run: Run, s: Summary) -> str:
    score = f"{round(100 * s.passed / s.scored)}%" if s.scored else "—"
    cost_note = f"list prices, {PRICES_AS_OF}"
    if s.cost_usd is None:
        cost_note = "no known price or token counts"
    elif s.cost_missing:
        cost_note = f"without {s.cost_missing} calls of unknown cost"
    has_tokens = s.input_tokens + s.output_tokens > 0
    cards = [
        _card("Score", score, f"{s.passed} of {s.scored} passed"),
        _card("Errors", str(s.errors), f"of {run.item_count} items"),
        _card(
            "Latency (median)",
            "—" if s.latency_p50 is None else f"{s.latency_p50:,} ms",
            "" if s.latency_p95 is None else f"95% within {s.latency_p95:,} ms",
        ),
        _card(
            "Tokens",
            f"{s.input_tokens + s.output_tokens:,}" if has_tokens else "—",
            f"{s.input_tokens:,} in, {s.output_tokens:,} out" if has_tokens else "not reported",
        ),
        _card("Estimated cost", "unknown" if s.cost_usd is None else money(s.cost_usd), cost_note),
    ]
    a = s.agreement
    if a.rated:
        cards.append(
            _card(
                "Agrees with human",
                f"{round(100 * a.agreed / a.rated)}%",
                f"{a.agreed} of {a.rated} rated, "
                f"{a.wrongly_passed} wrongly passed, {a.wrongly_failed} wrongly failed",
            )
        )
    return "".join(cards)


def _row(r: ResultOut) -> str:
    verdict = _verdict(r)
    reason = f'<div class="reason">{escape(r.judge_reason)}</div>' if r.judge_reason else ""
    human = _pass_fail(r.human_passed)
    note = f'<div class="reason">{escape(r.human_note)}</div>' if r.human_note else ""
    answer = r.error if r.status == "failed" else r.output
    expected = " or ".join(accepted_answers(r.expected)) or "—"
    return (
        f"<tr><td>{r.position + 1}</td>"
        f'<td class="text">{escape(_input_text(r.input))}</td>'
        f'<td class="text">{escape(expected)}</td>'
        f'<td class="text">{escape(answer or "")}</td>'
        f'<td><span class="{verdict}">{verdict}</span>{reason}</td>'
        f'<td><span class="{human}">{human or "—"}</span>{note}</td></tr>'
    )


def html_report(run: Run, results: Sequence[ResultOut]) -> str:
    # Misses first: they are what a reader of a report wants to see.
    order = {"fail": 0, "error": 0}
    rows = sorted(results, key=lambda r: (order.get(_verdict(r), 1), r.position))
    settings = "".join(
        f", {escape(name.replace('_', ' '))} {escape(str(value))}"
        for name, value in run.params.items()
        if value is not None
    )
    unfinished = (
        ""
        if run.status == "succeeded"
        else f'<p class="fail">This run is {escape(run.status)}'
        f"{': ' + escape(run.error) if run.error else ''}. The numbers may be incomplete.</p>"
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(run.name)} - EvalForge report</title><style>{_STYLE}</style></head><body>
<h1>{escape(run.name)}</h1>
<div class="meta">{escape(run.provider)}/{escape(run.model)}, scored by \
{SCORER_LABEL[run.scorer]}{settings}<br>
Dataset version {run.version}, {run.item_count} items, \
started {run.created_at:%d %B %Y, %H:%M} UTC, run {run.id}</div>
{unfinished}
<div class="cards">{_cards(run, summarise(results))}</div>
<h2>Prompt template</h2><pre>{escape(run.prompt_template)}</pre>
<h2>Every answer, misses first</h2>
<table><thead><tr><th>#</th><th>Input</th><th>Expected</th><th>Output</th><th>Verdict</th>
<th>Human</th></tr></thead><tbody>
{"".join(_row(r) for r in rows)}
</tbody></table>
<p><small>The human column never changes the score. Costs are estimates from token counts and
list prices on {PRICES_AS_OF}. Calls that failed are not included.</small></p>
</body></html>
"""
