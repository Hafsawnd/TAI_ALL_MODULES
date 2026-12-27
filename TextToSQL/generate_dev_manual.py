"""Generate Dev_Manual.pdf -- a developer reference for ChatBot_Script_v2.py.

Usage:
    pip install reportlab
    python generate_dev_manual.py
"""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


OUTPUT = "Dev_Manual.pdf"


def build_styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle(
        name="H1Custom",
        parent=s["Heading1"],
        fontSize=18, leading=22, spaceBefore=14, spaceAfter=8,
        textColor=colors.HexColor("#1f3a5f"),
    ))
    s.add(ParagraphStyle(
        name="H2Custom",
        parent=s["Heading2"],
        fontSize=13, leading=16, spaceBefore=12, spaceAfter=4,
        textColor=colors.HexColor("#2b5a8c"),
    ))
    s.add(ParagraphStyle(
        name="H3Custom",
        parent=s["Heading3"],
        fontSize=11, leading=14, spaceBefore=8, spaceAfter=2,
        textColor=colors.HexColor("#3d3d3d"),
    ))
    s.add(ParagraphStyle(
        name="Body",
        parent=s["BodyText"],
        fontSize=10, leading=14, spaceAfter=6,
    ))
    s.add(ParagraphStyle(
        name="CodeBlock",
        fontName="Courier",
        fontSize=8.5, leading=10.5,
        leftIndent=10, rightIndent=10, spaceBefore=4, spaceAfter=6,
        backColor=colors.HexColor("#f4f4f4"),
        borderColor=colors.HexColor("#dddddd"),
        borderWidth=0.5, borderPadding=6,
    ))
    return s


def H1(text, st): return Paragraph(text, st["H1Custom"])
def H2(text, st): return Paragraph(text, st["H2Custom"])
def H3(text, st): return Paragraph(text, st["H3Custom"])
def P(text, st):  return Paragraph(text, st["Body"])
def CODE(text, st): return Preformatted(text, st["CodeBlock"])


def kv_table(rows):
    t = Table(rows, colWidths=[3.8 * cm, 12 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2b5a8c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cccccc")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def build_story(st):
    s = []

    # ----- Title -----
    s.append(H1("TextToSQL &mdash; Developer Manual", st))
    s.append(P("Reference for <b>ChatBot_Script_v2.py</b>: an Ollama-backed text-to-SQL "
               "chatbot over invoice / vessel revenue data. Supports both a live PostgreSQL "
               "target table and an offline Excel workbook loaded into in-memory SQLite.", st))
    s.append(Spacer(1, 6))

    # ----- 1. Overview -----
    s.append(H2("1. Overview", st))
    s.append(P("The chatbot converts natural-language questions into SQL, executes them, "
               "and returns answers as titled tables plus a short plain-English summary. "
               "It is designed for the <b>vessel_invoice_lines</b> table (aggregated container "
               "invoice line totals, produced by an Oracle-sourced ETL).", st))
    s.append(P("Two LLM calls per question: a <b>planner</b> that decides how many SQL "
               "queries are needed, and a <b>summarizer</b> that turns the results into prose. "
               "Both calls use the same local Ollama model.", st))

    # ----- 2. Quick start -----
    s.append(H2("2. Quick start", st))
    s.append(H3("Install dependencies", st))
    s.append(CODE(
        "pip install pydantic pandas openpyxl sqlalchemy\n"
        "pip install langchain-ollama langchain-community langchain-core\n"
        "pip install psycopg2-binary   # only if USE_POSTGRES=True\n"
        "ollama pull qwen2.5-coder:3b",
        st,
    ))
    s.append(H3("Run", st))
    s.append(CODE("python .\\ChatBot_Script_v2.py", st))
    s.append(P("On startup the script loads the data source, the model, and drops into "
               "an interactive '&gt;&gt;&gt; ' prompt. Type 'quit' to exit.", st))

    # ----- 3. Config flags -----
    s.append(H2("3. Configuration flags", st))
    s.append(P("All flags live at the top of <b>ChatBot_Script_v2.py</b> (lines 12-31). "
               "Flip a boolean and re-run; no CLI args.", st))
    s.append(Spacer(1, 4))
    s.append(kv_table([
        ["Flag", "Effect"],
        ["USE_POSTGRES", "True = connect to live PG via CONNECTION_STRING (needs VPN). "
                         "False = read EXCEL_PATH into in-memory SQLite."],
        ["RUN_TESTS", "True = run 25 baked questions before the interactive prompt. "
                       "False = go straight to interactive mode."],
        ["DEV_MODE", "True = print planner output, generated SQL, scope-match debug. "
                      "False = clean user view (titled tables + summary only)."],
        ["MODEL_NAME", "Ollama model tag. Default 'qwen2.5-coder:3b'. Switch to 'llama3:8b' "
                       "or 'qwen2.5:3b' if needed (all must be ollama pull'd first)."],
        ["CONNECTION_STRING", "SQLAlchemy URL for PostgreSQL when USE_POSTGRES=True."],
        ["EXCEL_PATH", "Path to the .xlsx workbook used when USE_POSTGRES=False."],
        ["EXCEL_TABLE_NAME", "Logical name of the in-memory SQLite table. Keep equal to the "
                              "PG table name so prompts and examples stay valid."],
    ]))

    s.append(PageBreak())

    # ----- 4. Pipeline -----
    s.append(H2("4. Pipeline (per question)", st))
    s.append(CODE(
        "user question\n"
        "     |\n"
        "     v\n"
        "extract_linked_columns()  -- keyword match against SCHEMA_MAP\n"
        "     |\n"
        "  empty? -> OFF_TOPIC_REPLY (bilingual EN/FR)  [no LLM call]\n"
        "     |\n"
        "     v\n"
        "plan_queries(question)    [LLM call #1: planner]\n"
        "     |  returns [{title, sql}, ...]\n"
        "     v\n"
        "for each section:\n"
        "    is_safe_query(sql)                -- blocks DDL/DML\n"
        "    post_process_sql(sql, question)   -- portability + sanity fixes\n"
        "    df = pd.read_sql(sql, ENGINE)\n"
        "    format money cols as 'X,XXX.XX EUR'\n"
        "    print '### title' + table\n"
        "    collect df\n"
        "     |\n"
        "     v\n"
        "render_final_summary(question, dfs)   [LLM call #2: summarizer]\n"
        "    -> 3 to 6 sentence plain-English summary, ends with\n"
        "       'See the tables above for the full breakdown.'\n",
        st,
    ))

    # ----- 5. Components -----
    s.append(H2("5. Component reference", st))
    s.append(kv_table([
        ["Function", "Role"],
        ["build_db()", "Builds ENGINE (global SQLAlchemy engine). Branches on USE_POSTGRES."],
        ["is_safe_query(sql)", "Returns (ok, blocked_keyword). Rejects DROP/DELETE/INSERT/etc."],
        ["extract_linked_columns(q)",
         "Returns the set of SCHEMA_MAP descriptions the question matches. Empty = off-topic."],
        ["links_schema(q)",
         "Renders the linked columns as a TABLE/COLUMNS string for prompt injection."],
        ["get_dynamic_examples(q)",
         "Scores EXAMPLE_BANK by keyword overlap, returns top-2 few-shot examples."],
        ["build_prompt(q, fmt)", "Assembles the single-query fallback prompt."],
        ["plan_queries(q)",
         "LLM #1 (planner). Returns a list of {title, sql} sections. 1 = narrow, 5-8 = broad."],
        ["post_process_sql(sql, q)",
         "TOP N -> LIMIT N; [col] -> col; IS TRUE -> = 1; strip stray LIMIT on aggregates."],
        ["execute_section(title, sql, q)",
         "Run one section: safety check, post-process, pd.read_sql, EUR-format, print, return df."],
        ["render_final_summary(q, results)",
         "LLM #2 (summarizer). Feeds question + first-12-rows of each df to produce prose."],
        ["run_invoice_query(q)",
         "Orchestrator. Scope guard -> planner -> per-section execution -> final summary."],
        ["_run_single_query_fallback(q)",
         "If the planner returns nothing, build one SQL via the old prompt and route through "
         "execute_section + render_final_summary."],
    ]))

    s.append(PageBreak())

    # ----- 6. Extending -----
    s.append(H2("6. Extending the chatbot", st))

    s.append(H3("6.1 Add a new column to the schema", st))
    s.append(P("When the underlying table gains a column, add an entry to <b>SCHEMA_MAP</b> "
               "keyed by a likely user phrase, with the column type + concise description:", st))
    s.append(CODE(
        '"vessel": "vessel_name (VARCHAR) - Name of the carrier vessel.",',
        st,
    ))
    s.append(P("Also update <b>FULL_SCHEMA</b> (the planner's reference) so the planner knows "
               "the column exists.", st))

    s.append(H3("6.2 Add a new few-shot example", st))
    s.append(P("Append to <b>EXAMPLE_BANK</b>:", st))
    s.append(CODE(
        '{\n'
        '    "keywords": ["per vessel", "by vessel"],\n'
        '    "question": "Show total revenue per vessel for 2026.",\n'
        '    "sql": "SELECT vessel_name, SUM(amount) FROM vessel_invoice_lines '
        'WHERE competence_year = 2026 GROUP BY vessel_name"\n'
        '}',
        st,
    ))

    s.append(H3("6.3 Switch data source", st))
    s.append(P("Set <b>USE_POSTGRES=True</b> (and update CONNECTION_STRING / VPN access) "
               "to query the live database. Set False (and update EXCEL_PATH) to use a local "
               "workbook. SQLite is created in memory each startup &mdash; no persistence.", st))

    s.append(H3("6.4 Swap the LLM", st))
    s.append(P("Edit <b>MODEL_NAME</b>. The model must already be pulled by Ollama "
               "(<code>ollama list</code> to check, <code>ollama pull X</code> to add). "
               "Recommended for SQL workloads: 'qwen2.5-coder:3b' (default), "
               "'qwen2.5-coder:7b', 'llama3:8b'.", st))

    s.append(H3("6.5 Tighten or relax LIMIT behavior", st))
    s.append(P("LIMIT is applied (a) when the user explicitly names N (top 5, first 10, etc.), "
               "(b) when the user asks to 'list all' / 'show all' (capped at 15), and (c) "
               "stripped from scalar aggregates. Logic lives in <b>post_process_sql()</b>.", st))

    # ----- 7. Troubleshooting -----
    s.append(H2("7. Troubleshooting", st))
    s.append(kv_table([
        ["Symptom", "Likely cause / fix"],
        ["psycopg2.OperationalError: connection to server ... timed out",
         "PG server unreachable. Check VPN, ping the host, verify port. As fallback flip "
         "USE_POSTGRES=False."],
        ["ResponseError: model 'X' not found",
         "Ollama doesn't have that model. Run 'ollama pull X' first."],
        ["ModuleNotFoundError: psycopg2",
         "pip install psycopg2-binary"],
        ["ModuleNotFoundError: pandas / openpyxl / sqlalchemy",
         "pip install pandas openpyxl sqlalchemy"],
        ["bind: Only one usage of each socket address (Ollama)",
         "Ollama already running. Either use the running one, or 'taskkill /F /IM ollama.exe' "
         "first."],
        ["sqlite3.OperationalError: no such column: is_reefer",
         "Excel column names didn't match the boolean rename map. Check the load output "
         "'Loaded N rows, columns: [...]' and adjust the rename in build_db()."],
        ["Planner returns 0 sections",
         "Falls back to single-query path automatically. Check that DEV_MODE shows the "
         "planner output; the model may be returning malformed JSON."],
    ]))

    s.append(PageBreak())

    # ----- 8. Off-topic handling -----
    s.append(H2("8. Off-topic / scope handling", st))
    s.append(P("Two layers reject non-revenue questions:", st))
    s.append(P("<b>Pre-LLM scope guard</b>: if the question does not mention any key from "
               "SCHEMA_MAP (e.g. 'tu peux parler en francais ?'), no LLM call is made and the "
               "bilingual OFF_TOPIC_REPLY is returned.", st))
    s.append(P("<b>Post-LLM fallback</b>: if the planner returns no JSON, the fallback prompt "
               "is empty, or the model returns an empty 'sql' key, the same reply is shown.", st))
    s.append(P("Edit the <b>OFF_TOPIC_REPLY</b> constant near the SCHEMA_MAP section to "
               "customize.", st))

    # ----- 9. File inventory -----
    s.append(H2("9. File inventory", st))
    s.append(kv_table([
        ["File", "Purpose"],
        ["ChatBot_Script_v2.py",
         "Main script. Ollama backend, both data sources, planner+summarizer pipeline."],
        ["ChatBot_Script_HF.py",
         "Alternative: loads Qwen2.5-Coder via Hugging Face transformers directly "
         "(no Ollama, uses bitsandbytes for 4-bit quant)."],
        ["ChatBot_Script_GGUF.py",
         "Alternative: loads an Ollama-managed GGUF blob via llama-cpp-python "
         "(bypasses the Ollama server)."],
        ["generate_dev_manual.py", "This script. Produces Dev_Manual.pdf via reportlab."],
        ["Dev_Manual.pdf", "Output: this document."],
    ]))

    # ----- 10. License of caution -----
    s.append(H2("10. Operating notes", st))
    s.append(P("&bull; Temperature is 0 for determinism; same question should produce same SQL.", st))
    s.append(P("&bull; The summarizer receives only the first 12 rows of each section to keep "
               "the prompt small (qwen2.5-coder:3b context window).", st))
    s.append(P("&bull; All amounts are treated as EUR; rendered as 'X,XXX.XX EUR' in tables "
               "and the summary.", st))
    s.append(P("&bull; The script intentionally calls the LLM twice per question. To trim cost, "
               "you could cache plans for repeated questions or short-circuit the summarizer "
               "for single-scalar results.", st))

    return s


def main():
    styles = build_styles()
    doc = SimpleDocTemplate(
        OUTPUT,
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title="TextToSQL Dev Manual",
        author="Tanger Alliance",
    )
    doc.build(build_story(styles))
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
