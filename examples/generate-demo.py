#!/usr/bin/env python3
"""Generate the demo conversation (broken fixture) for live-context-optimizer.

Writes examples/demo-conversation-broken.jsonl — a synthetic coding-agent
session about an "Acme invoices" app. All content is INVENTED demo data
(fake file names, fake invoice rows, fake log lines); no real user data,
no real credentials, no real prompt text from any production system.

What is deliberately broken in this fixture (mirrors research report §3):
- T1: a tool result dumping a 90-file listing the agent never needed.
- T2: a full controller file pasted into context.
- T3–T5: the SAME database query run 3 times, each time re-sending an
  identical 150-row result (loop / repeat leak; each repeat is taxed on
  every following turn because the API is stateless).
- T6: a verbose assistant summary restating facts already on record.
- System prompt: a timestamp + request-id inside the stable prefix
  (cache-hygiene problem — the prefix can never hit the cache).
- No budget, no step limit in the session itself (the guard config lives
  only as a FACT line in T7).

Facts the fidelity probes check live in turns 6–7 (older than the
last-5 window), so the prune must preserve them via the FACT: /
DECISION: extractor in run-demo.py — that is the point of the demo.

Deterministic: same output on every run (no randomness, no timestamps
generated at runtime — the timestamp in the system prompt is a fixed
string, part of the fixture).
"""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "demo-conversation-broken.jsonl")

MESSAGES = []


def add(role, layer, content, turn=None, name=None):
    msg = {"role": role, "layer": layer, "content": content}
    if turn is not None:
        msg["turn"] = turn
    if name is not None:
        msg["name"] = name
    MESSAGES.append(msg)


SYSTEM_PROMPT = """You are an expert coding assistant working on the Acme invoices app (Laravel + MySQL).
Session started: 2026-11-30T10:00:00Z. Request id: req-9f2c4a1e-77b1-4a3d-9c2e-1a2b3c4d5e6f.
Rules: never print a secret; never run a migration against production; money is integer cents or decimal, never float; every fix carries measured before/after numbers; if a tool call fails twice with the same arguments, stop and report instead of retrying.
You have these tools: list_files, read_file, run_query, write_file, run_tests, search_code.
Answer in the user's language (Indonesian) when the user writes Indonesian; otherwise English.
Keep answers short and factual. Do not restate the whole conversation history in your replies.
Max steps per task: 25.
"""

TOOL_DEFINITIONS = """Tool definitions (billed as input on EVERY request):
1. list_files(path: string, recursive: boolean) — list files under path. Returns one line per file.
2. read_file(path: string, offset?: integer, limit?: integer) — read a file. Returns the full file content unless offset/limit is given; prefer limit 80.
3. run_query(sql: string, limit?: integer) — run a read-only SELECT against MySQL. Returns rows as CSV. Default limit 150; never SELECT * without a LIMIT on a large table.
4. write_file(path: string, content: string) — write a file. Overwrites without asking.
5. run_tests(filter?: string) — run the PHPUnit suite, optionally filtered. Returns the full test log.
6. search_code(pattern: string, path?: string) — grep the codebase. Returns matching lines with file:line.
Notes: tool results are re-sent on every following turn. Prefer small results: use limit/offset, grep before reading, and never dump a whole table.
"""


def file_listing():
    lines = ["app/Http/Controllers/InvoiceController.php",
             "app/Http/Controllers/StripeWebhookController.php",
             "app/Models/Invoice.php", "app/Models/User.php",
             "routes/api.php", "routes/web.php",
             "database/migrations/2026_01_01_000001_create_invoices_table.php",
             "config/database.php", "composer.json", "package.json"]
    for i in range(80):
        lines.append("vendor/acme/package-%02d/src/Handler%02d.php" % (i, i))
    return "list_files(app/, recursive=true) returned 90 files:\n" + "\n".join(lines)


def controller_file():
    lines = ["<?php", "", "namespace App\\Http\\Controllers;",
             "", "use App\\Models\\Invoice;",
             "use Illuminate\\Http\\Request;",
             "", "class InvoiceController extends Controller",
             "{",
             "    // Export all invoices to CSV. Currently slow: loads every row,",
             "    // formats each one in PHP, then streams the response.",
             "    public function export(Request $request)",
             "    {",
             "        $invoices = Invoice::all(); // N+1 risk: no eager load, no chunk",
             "        $rows = [];",
             "        foreach ($invoices as $invoice) {",
             "            $rows[] = [$invoice->id, $invoice->number, $invoice->total_cents];",
             "        }",
             "        return response()->streamDownload(function () use ($rows) {",
             "            $out = fopen('php://output', 'w');",
             "            foreach ($rows as $row) { fputcsv($out, $row); }",
             "            fclose($out);",
             "        }, 'invoices-2026-11.csv');",
             "    }",
             "}"]
    # Pad with a long docblock and repeated helper stubs, the way a real
    # pasted file inflates context: 60 lines of boilerplate.
    for i in range(60):
        lines.append("// helper stub %02d: formats invoice line %02d for the export view" % (i, i))
    return "read_file(app/Http/Controllers/InvoiceController.php) returned 85 lines:\n" + "\n".join(lines)


def invoice_rows():
    lines = ["Query OK, 150 rows shown of 120000 total.",
             "id,number,total_cents,status,created_at"]
    for i in range(150):
        lines.append("%d,INV-%04d,%d,paid,2026-11-%02d" % (
            1001 + i, 1001 + i, 1000 + (i * 37) % 90000, (i % 28) + 1))
    lines.append("Conclusion: the invoices table holds 120000 rows; the export query scans all of them.")
    return "\n".join(lines)


def verbose_summary():
    paras = [
        "Here is a full summary of everything we have done so far in this session, restated in full for completeness. ",
        "We started by listing the files in the app directory, which returned ninety files including the controllers, models, routes, migrations, configuration files, and eighty vendor handler files. ",
        "Then we read the InvoiceController file, which contains the export method that loads every invoice with Invoice::all() and formats each row in PHP before streaming a CSV download. ",
        "Then we checked the database, which showed one hundred and fifty invoice rows out of a total of one hundred and twenty thousand rows in the invoices table. ",
        "Then we checked the database again with the same query, and then we checked it a third time with the same query, and each time the same one hundred and fifty rows came back. ",
        "The export is slow because it loads all rows at once instead of chunking, and because it formats every row in PHP, and because there is no index serving the export order. ",
        "The invoice total we agreed on is 49900 cents, and the money rule is integer cents, and the webhook handler lives in app/Http/Controllers/StripeWebhookController.php, ",
        "and the export file is called invoices-2026-11.csv, and the loop guard limit is 25 steps. ",
        "To summarize the summary: files were listed, the controller was read, the database was checked three times, and the export is slow. ",
        "Next steps are to chunk the export, add the missing index, and re-measure. ",
    ]
    # Repeat the paragraph block 6x: verbose output that re-states the
    # same facts — the output-bloat leak (output costs 5x input).
    return " ".join(paras * 6)


def main():
    add("system", "system_prompt", SYSTEM_PROMPT)
    add("system", "tool_definitions", TOOL_DEFINITIONS)

    add("user", "history", "Add a CSV export for invoices.", turn=1)
    add("assistant", "output",
        "I will list the files first to locate the export code.", turn=1)
    add("tool", "tool_result", file_listing(), turn=1, name="list_files")

    add("user", "history", "Why is the export slow?", turn=2)
    add("assistant", "output",
        "Reading the controller to see how the export is built.", turn=2)
    add("tool", "tool_result", controller_file(), turn=2, name="read_file")

    add("user", "history", "Check the database — how big is the invoices table?", turn=3)
    add("assistant", "output", "Running a SELECT over the invoices table.", turn=3)
    add("tool", "tool_result", invoice_rows(), turn=3, name="run_query")

    add("user", "history", "Check the database again, same query.", turn=4)
    add("assistant", "output", "Running the same SELECT again.", turn=4)
    add("tool", "tool_result", invoice_rows(), turn=4, name="run_query")

    add("user", "history", "Check it once more, same query.", turn=5)
    add("assistant", "output", "Running the same SELECT a third time.", turn=5)
    add("tool", "tool_result", invoice_rows(), turn=5, name="run_query")

    add("user", "history", "Summarize the status so far.", turn=6)
    add("assistant", "output", verbose_summary(), turn=6)

    add("user", "history", "Decide the money rule and record the key facts.", turn=7)
    add("assistant", "output",
        "DECISION: money is handled as integer cents, never float.\n"
        "FACT: invoice total is 49900 cents.\n"
        "FACT: webhook handler is app/Http/Controllers/StripeWebhookController.php.\n"
        "FACT: export file is invoices-2026-11.csv.\n"
        "FACT: invoices table holds 120000 rows.\n"
        "FACT: loop guard limit is 25 steps per task.\n"
        "These facts are recorded and must survive any context prune.", turn=7)

    add("user", "history", "Draft the chunked export — read the routes file first.", turn=8)
    add("assistant", "output",
        "Reading routes/api.php to find where the export route is registered.", turn=8)
    add("tool", "tool_result",
        "read_file(routes/api.php) returned 12 lines:\n"
        "Route::get('/invoices/export', [InvoiceController::class, 'export']);\n"
        "Route::post('/webhooks/stripe', [StripeWebhookController::class, 'handle']);\n"
        "// 10 more route lines omitted for brevity in this demo fixture.",
        turn=8, name="read_file")

    add("user", "history", "Does the webhook handler need any change for the export?", turn=9)
    add("assistant", "output",
        "No. The webhook handler is separate from the export; leave it unchanged.", turn=9)

    add("user", "history", "Confirm the export filename.", turn=10)
    add("assistant", "output", "Confirmed: the export file is invoices-2026-11.csv.", turn=10)

    add("user", "history", "Confirm the row count and the invoice total.", turn=11)
    add("assistant", "output",
        "Confirmed: 120000 rows in the invoices table; invoice total 49900 cents.", turn=11)

    add("user", "history", "Final check before we ship the export fix.", turn=12)
    add("assistant", "output",
        "Ready: chunked export, index added, facts recorded, guard limit 25 steps.", turn=12)

    with open(OUT, "w", encoding="utf-8") as fh:
        for msg in MESSAGES:
            fh.write(json.dumps(msg, ensure_ascii=False) + "\n")
    print("wrote %s (%d messages)" % (OUT, len(MESSAGES)))


if __name__ == "__main__":
    main()
