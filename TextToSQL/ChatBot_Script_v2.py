import json
import re
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from pydantic import BaseModel, Field
from langchain_ollama import OllamaLLM
from langchain_community.utilities import SQLDatabase
from langchain_core.output_parsers import JsonOutputParser

ENGINE = None  # set in build_db; used by pandas-based execution / rendering

# Force pandas to render large floats with comma-separated thousands instead of
# scientific notation (e.g. 7,847,499,645.00 not 7.847500e+09). Applies to the
# digest fed to the summary LLM; execute_section already formats its own cells.
pd.options.display.float_format = "{:,.2f}".format

# ---------------------------------------------------------------------------
# DATA SOURCE TOGGLE
#   True  -> live PostgreSQL (needs VPN + DB reachable at CONNECTION_STRING)
#   False -> local Excel file loaded into in-memory SQLite (offline, no VPN)
# ---------------------------------------------------------------------------
USE_POSTGRES = True

# ---------------------------------------------------------------------------
# TEST SUITE TOGGLE
#   True  -> run the built-in 25 test questions, THEN drop into interactive Q/A
#   False -> skip tests, go straight to interactive Q/A
# ---------------------------------------------------------------------------
RUN_TESTS = False

# ---------------------------------------------------------------------------
# DEV MODE TOGGLE
#   True  -> show planner output, generated SQL, debug column matches (engineer view)
#   False -> hide all of the above; user sees only section tables + final summary
# ---------------------------------------------------------------------------
DEV_MODE = True

CONNECTION_STRING = (
    "postgresql+psycopg2://root:Initial123@10.20.33.110:9069/ai_db"
)

# Local OneDrive-synced copy of the SharePoint workbook
# (web URL: https://tangeralliance-my.sharepoint.com/personal/fayssal_ourezzouq_tangeralliance_com/Documents/temperary_data.xlsx)
EXCEL_PATH = r"C:\Users\fayssal.ourezzouq\Downloads\temperary_data.xlsx"
EXCEL_TABLE_NAME = "vessel_invoice_lines"  # keep same as PG table so prompts/examples still work

MODEL_NAME = "qwen2.5-coder:3b"


def build_db() -> SQLDatabase:
    global ENGINE
    if USE_POSTGRES:
        print("### Connecting to PostgreSQL...")
        ENGINE = create_engine(CONNECTION_STRING)
        return SQLDatabase(ENGINE)

    print(f"### Loading Excel into in-memory SQLite: {EXCEL_PATH}")
    df = pd.read_excel(EXCEL_PATH)
    # Normalize column names to snake_case so prompts/examples match
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    df = df.rename(columns={
        "isreefer": "is_reefer",
        "isoog": "is_oog",
        "isfull": "is_full",
        "isimo": "is_imo",
    })
    # Coerce flag columns to real booleans regardless of source format ('Y'/'N', 1/0, True/False)
    for col in ("is_reefer", "is_oog", "is_full", "is_imo"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip().str.upper().isin(("Y", "TRUE", "1", "YES"))

    # StaticPool + check_same_thread=False keeps a SINGLE shared connection so the
    # in-memory database persists across FastAPI worker threads. Without this each
    # request opens a fresh connection -> empty :memory: -> "no such table" errors.
    ENGINE = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    df.to_sql(EXCEL_TABLE_NAME, ENGINE, index=False, if_exists="replace")
    print(f"### Loaded {len(df)} rows, columns: {list(df.columns)}")
    return SQLDatabase(ENGINE)


print("### Loading model...")
db = build_db()
llm = OllamaLLM(model=MODEL_NAME, temperature=0)

DANGEROUS_KEYWORDS = {"drop", "delete", "truncate", "insert", "update", "alter", "exec", "execute"}

def is_safe_query(sql: str) -> tuple[bool, str]:
    lower = sql.lower()
    for kw in DANGEROUS_KEYWORDS:
        if re.search(r"\b" + re.escape(kw) + r"\b", lower):
            return False, kw
    return True, ""

class SQLResponse(BaseModel):
    sql: str = Field(description="The PostgreSQL query.")
    explanation: str = Field(description="Logic explanation.")

parser = JsonOutputParser(pydantic_object=SQLResponse)

EXAMPLE_BANK = [
    {
        "keywords": ["show me all", "find all", "list the individual", "list all", "show all rows", "details of"],
        "question": "Show me all invoice lines for payer '300007' in month 3 of 2026.",
        "sql": "SELECT payer, competence_month, competence_year, amount FROM vessel_invoice_lines WHERE payer = '300007' AND competence_year = 2026 AND competence_month = 3 LIMIT 15"
    },
    {
        "keywords": ["how many", "count", "number of", "total rows"],
        "question": "How many invoice line rows are recorded in total?",
        "sql": "SELECT COUNT(*) AS row_count FROM vessel_invoice_lines"
    },
    {
        "keywords": ["top", "highest", "most", "best", "least", "expensive"],
        "question": "What are the top 3 payers by total amount invoiced?",
        "sql": "SELECT payer, SUM(amount) AS total_amount FROM vessel_invoice_lines GROUP BY payer ORDER BY total_amount DESC LIMIT 3"
    },
    {
        "keywords": ["month", "year", "date", "per month", "by month"],
        "question": "Show me the total revenue per month for the year 2026.",
        "sql": "SELECT competence_month, SUM(amount) AS total_revenue FROM vessel_invoice_lines WHERE competence_year = 2026 GROUP BY competence_month ORDER BY competence_month"
    },
    {
        "keywords": ["reefer", "full", "imo", "dangerous", "oog", "empty"],
        "question": "What is the total amount for reefer rows?",
        "sql": "SELECT SUM(amount) AS total_amount FROM vessel_invoice_lines WHERE is_reefer = TRUE"
    },
    {
        "keywords": ["exceeding", "more than", "less than", "over", "under", "between"],
        "question": "Which payers have a total invoice amount exceeding 1,000,000?",
        "sql": "SELECT payer, SUM(amount) AS total_amount FROM vessel_invoice_lines GROUP BY payer HAVING SUM(amount) > 1000000"
    }
]

def get_dynamic_examples(user_question: str) -> str:
    question_lower = user_question.lower()
    scored = []
    for example in EXAMPLE_BANK:
        score = sum(1 for kw in example["keywords"] if kw in question_lower)
        if score > 0:
            scored.append((score, example))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [ex for _, ex in scored[:2]] or EXAMPLE_BANK[:2]

    return "".join(
        f"Example {i}:\nQuestion: {ex['question']}\nSQL: {ex['sql']}\n\n"
        for i, ex in enumerate(selected, 1)
    )

SCHEMA_MAP = {
    "reefer": "is_reefer (BOOLEAN) - TRUE/FALSE. Use ONLY if 'reefer' or 'refrigerated' is requested.",
    "oog": "is_oog (BOOLEAN) - TRUE/FALSE. Out of Gauge flag. Use ONLY if 'oog' or 'out of gauge' is requested.",
    "full": "is_full (BOOLEAN) - TRUE/FALSE. Use is_full = TRUE for full, is_full = FALSE for empty.",
    "empty": "is_full (BOOLEAN) - TRUE/FALSE. Use is_full = FALSE for empty.",
    "imo": "is_imo (BOOLEAN) - TRUE/FALSE. Use if 'imo', 'dangerous', or 'hazard' is requested.",
    "dangerous": "is_imo (BOOLEAN) - TRUE/FALSE. Use if 'imo', 'dangerous', or 'hazard' is requested.",

    "month": "competence_month (SMALLINT) - Integer 1-12 (NOT a string, no leading zero).",
    "year": "competence_year (SMALLINT) - Four digit integer e.g. 2026 (NOT a string).",

    "activity id": "activity_id (INTEGER) - Technical ID identifying the type of operation.",
    "activity": "activity_description (VARCHAR) - Description text of operations.",
    "operation": "activity_description (VARCHAR) - Description text of operations.",
    "text code": "invoice_line_txt_code (VARCHAR) - Internal shorthand code for an invoice item row.",
    "line text": "invoice_line_txt (VARCHAR) - Explanatory text string for the invoice row.",
    "amount": "amount (NUMERIC) - Aggregated financial value (SUM of source AMOUNT over grouping keys). Use SUM() for totals across rows.",
    "revenue": "amount (NUMERIC) - Aggregated financial value. Use SUM() for revenue totals.",
    "price": "amount (NUMERIC) - Aggregated financial value. Use SUM() for revenue totals.",
    "total": "amount (NUMERIC) - For 'total' phrasing, use SUM(amount).",
    "invoice": "vessel_invoice_lines table - generic invoice line reference; use SUM(amount) for amounts or COUNT(*) for counts.",
    "row": "vessel_invoice_lines table - row reference. Use COUNT(*) for row counts.",
    "rows": "vessel_invoice_lines table - row reference. Use COUNT(*) for row counts.",
    "line": "vessel_invoice_lines table - invoice line reference.",
    "lines": "vessel_invoice_lines table - invoice line reference.",
    "record": "vessel_invoice_lines table - record reference. Use COUNT(*) for counts.",
    "records": "vessel_invoice_lines table - record reference. Use COUNT(*) for counts.",

    "payer": "payer (VARCHAR) - The paying client entity name.",
    "customer": "customer_id (VARCHAR) - Unique account identifier for clients.",
    "sap": "sapcode (VARCHAR) - SAP financial accounting code.",
    "sapcode": "sapcode (VARCHAR) - SAP financial accounting code.",
    "class": "main_class (VARCHAR) - High-level invoice category derived from sapcode (e.g. '1- Handling', '2- Accessories', '3- Ancillaries', '4- Other Operational Revenues', '5- Commissions & Rebates').",
    "main class": "main_class (VARCHAR) - High-level invoice category derived from sapcode.",
    "description": "description (VARCHAR) - Detailed sub-category derived from sapcode (e.g. 'Transshipment', 'Local', 'Full storage', 'Empty storage', 'Surcharges', 'Reefer connection').",
}

OFF_TOPIC_REPLY = (
    "I can only answer questions about invoice revenue data "
    "(payer, customer, amount, activity, main_class, competence month/year, "
    "container flags like reefer/full/oog/imo). "
    "Please rephrase your question to ask about that data.\n"
    "Je ne reponds qu'aux questions sur les donnees de revenus de facturation. "
    "Veuillez reformuler votre question."
)


def extract_linked_columns(question: str) -> set[str]:
    """Return the SCHEMA_MAP descriptions matched by the question. Empty set = off-topic."""
    linked = set()
    qlower = question.lower()
    for key, description in SCHEMA_MAP.items():
        if key in qlower:
            linked.add(description)
    if re.search(r"\b(20\d{2})\b", qlower):
        linked.add(SCHEMA_MAP["year"])
    if "month" in qlower:
        linked.add(SCHEMA_MAP["month"])
    return linked


def links_schema(user_question: str) -> str:
    linked = extract_linked_columns(user_question)
    # Augmentation: a bare 1-12 digit also hints at a month when other context exists
    if linked and re.search(r"\b(0?[1-9]|1[0-2])\b", user_question.lower()):
        linked.add(SCHEMA_MAP["month"])

    if DEV_MODE:
        print(f"## Debug: Extracted linked columns for schema: {linked}")

    return "TABLE: vessel_invoice_lines\nVALID AVAILABLE COLUMNS:\n" + \
           "".join(f"- {col}\n" for col in linked)

def build_prompt(question, format_instructions):
    dynamic_schema = links_schema(question)
    dynamic_examples = get_dynamic_examples(question)

    return f"""
<system>
You are a deterministic PostgreSQL query generator. Respond ONLY with a valid JSON object matching the requested schema. Do not invent columns.
</system>

<database_schema>
{dynamic_schema}
</database_schema>

<strict_rules>
1. COLUMN VALIDATION: Never reference a column that is missing from the <database_schema> list above.
2. LIMITS: Use 'LIMIT N' at the END of the query (PostgreSQL syntax). NEVER use 'SELECT TOP N'.
3. VALUE SANITIZATION: Do not append text descriptors from the prompt into search strings (e.g. "Payer Name ACME" -> 'ACME').
4. BOOLEAN FLAGS: Columns starting with 'is_' are BOOLEAN. Use TRUE or FALSE, never 'Y' or 'N' and never quoted strings.
5. INTEGER PERIODS: competence_month and competence_year are SMALLINT integers. Use 2026 not '2026', use 3 not '03'.
6. GRAND TOTALS: Do NOT use a GROUP BY clause if calculating an overall total/count without group items.
7. NO AGGREGATION FOR RECORD LISTS: If the question uses phrases like "Show me all rows", "List the individual records", or "List the details", do NOT use SUM(), COUNT(), or GROUP BY. Select the individual columns directly with a LIMIT.
8. WHEN TO USE LIMIT: Apply LIMIT ONLY when (a) the question explicitly asks for a top-N / first-N / N highest / N lowest, OR (b) the question asks to "list all" / "show all" of raw rows (then cap at LIMIT 15). DO NOT append LIMIT to queries that already contain SUM(), COUNT(), AVG(), MIN(), MAX(), or GROUP BY without an explicit N in the question. A scalar aggregate (single number) NEVER needs LIMIT.
9. BOOLEAN COMPARISON: When comparing boolean columns, use '= TRUE' or '= FALSE' (with equals sign). Do NOT use 'IS TRUE' / 'IS FALSE' (not portable across SQLite).
10. TABLE: The ONLY table is vessel_invoice_lines. Do not reference any other table. Do not use brackets [] around identifiers.
</strict_rules>

<examples>
{dynamic_examples}
</examples>

{format_instructions}

<user_question>
{question}
</user_question>
"""


FULL_SCHEMA = """TABLE: vessel_invoice_lines
COLUMNS:
- is_reefer (BOOLEAN) - reefer container flag
- is_oog (BOOLEAN) - out-of-gauge container flag
- is_full (BOOLEAN) - full container flag (FALSE = empty)
- is_imo (BOOLEAN) - IMO / dangerous goods flag
- competence_month (SMALLINT, 1-12)
- competence_year (SMALLINT, e.g. 2026)
- activity_id (INTEGER)
- activity_description (VARCHAR)
- invoice_line_txt_code (VARCHAR)
- invoice_line_txt (VARCHAR)
- payer (VARCHAR)
- customer_id (VARCHAR)
- sapcode (VARCHAR)
- main_class (VARCHAR) - e.g. '1- Handling', '2- Accessories', '3- Ancillaries', '4- Other Operational Revenues', '5- Commissions & Rebates'
- description (VARCHAR) - sub-category
- amount (NUMERIC) - aggregated SUM of source AMOUNT
"""


def plan_queries(question: str) -> list[dict]:
    """Ask the LLM how many independent SQL queries the answer needs and which.
    Returns a list of {"title": str, "sql": str}. Empty list on failure."""
    plan_prompt = f"""
<system>
You are a query planner for an invoice analytics chatbot. Given a user question, decide which independent SQL queries (sections) are needed to answer it well.
- For a NARROW question (single metric, single dimension), return exactly 1 section.
- For a BROAD question (uses words like "summary", "resume", "overview", "report", "breakdown", "everything", "all dimensions", "complete picture"), return 7 to 10 sections, IN THIS ORDER:
    1. By Customer (GROUP BY customer_id)         -- ALWAYS first
    2. Grand Total                                 -- overall SUM(amount)
    3. By Main Class
    4. By Activity Description
    5. By Payer (GROUP BY payer)
    6. By Month (GROUP BY competence_month)
    7. By Reefer (GROUP BY is_reefer)
    8. By Full   (GROUP BY is_full)
    9. By OOG    (GROUP BY is_oog)
    10. By IMO   (GROUP BY is_imo)
- All sections must respect filters from the question (e.g. WHERE competence_year = 2026 applied everywhere if user asked about 2026).
- Each query is one independent SELECT against vessel_invoice_lines.
- Each section title is short (2-6 words), descriptive.
</system>

<schema>
{FULL_SCHEMA}
</schema>

<critical_rules>
1. NO DATE FUNCTIONS: There is no DATE / TIMESTAMP column. Time is stored as two SMALLINT columns: competence_month (1-12) and competence_year (e.g. 2026). NEVER use DATE_TRUNC, EXTRACT, TO_DATE, NOW(), CURRENT_DATE, or any function that expects a DATE. To group by month, use GROUP BY competence_month directly.
2. NO INVENTED COLUMNS: only columns listed in <schema> exist. There is no competence_date, no invoice_date, no vessel_name, no container_no.
3. ONE FLAG PER SECTION: container flags MUST be grouped one at a time. NEVER write a single query that groups by multiple is_xxx columns at once (it produces a cartesian explosion). Each flag gets its own section.
4. SYNTAX: Use PostgreSQL / SQLite compatible syntax. Use LIMIT N (not SELECT TOP). Use TRUE/FALSE for booleans. Use integer literals for competence_month and competence_year (2026 not '2026', 3 not '03').
5. CUSTOMER vs PAYER: customer_id (VARCHAR like 'HLC', 'MSK') and payer (VARCHAR like '300007') are DIFFERENT columns. Use customer_id for the "By Customer" section, payer for the "By Payer" section.
6. ORDERING: Always ORDER BY total_amount DESC inside grouped sections (after the GROUP BY).
</critical_rules>

<output_format>
Respond with ONLY a JSON object on a single line:
{{"sections": [{{"title": "...", "sql": "SELECT ..."}}, ...]}}
No prose, no markdown, no backticks.
</output_format>

<user_question>
{question}
</user_question>
"""
    raw = llm.invoke(plan_prompt)
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return []
    try:
        data = json.loads(match.group())
    except json.JSONDecodeError:
        return []
    sections = data.get("sections", []) if isinstance(data, dict) else []
    cleaned = []
    for s in sections:
        if isinstance(s, dict) and isinstance(s.get("sql"), str) and isinstance(s.get("title"), str):
            cleaned.append({"title": s["title"].strip(), "sql": s["sql"].strip()})
    return cleaned


def post_process_sql(sql: str, question: str) -> str:
    """Apply portability + sanity fixes that we apply to every SQL we run."""
    # SELECT TOP N -> LIMIT N
    top_match = re.search(r"SELECT\s+TOP\s+(\d+)\s+", sql, re.IGNORECASE)
    if top_match:
        n = top_match.group(1)
        sql = re.sub(r"SELECT\s+TOP\s+\d+\s+", "SELECT ", sql, count=1, flags=re.IGNORECASE)
        if "LIMIT" not in sql.upper():
            sql = sql.rstrip().rstrip(";") + f" LIMIT {n}"

    # [column] -> column
    sql = re.sub(r"\[([A-Za-z0-9_]+)\]", r"\1", sql)

    # IS TRUE / IS FALSE -> = 1 / = 0 (SQLite compat)
    sql = re.sub(r"\bIS\s+TRUE\b", "= 1", sql, flags=re.IGNORECASE)
    sql = re.sub(r"\bIS\s+FALSE\b", "= 0", sql, flags=re.IGNORECASE)

    # Strip useless trailing LIMIT from scalar aggregates / GROUP BY without explicit N
    qlower = question.lower()
    explicit_n = bool(re.search(r"\b(top|first|highest|lowest|least|most)\s+\d+\b", qlower)) \
        or bool(re.search(r"\b\d+\s+(highest|lowest|top|most|least)\b", qlower)) \
        or "list all" in qlower or "show all" in qlower \
        or "show me all" in qlower or "list the individual" in qlower
    has_agg = bool(re.search(r"\b(SUM|COUNT|AVG|MIN|MAX)\s*\(", sql, re.IGNORECASE))
    has_groupby = bool(re.search(r"\bGROUP\s+BY\b", sql, re.IGNORECASE))
    if (has_agg and not has_groupby and not explicit_n) or (has_groupby and not explicit_n):
        sql = re.sub(r"\s+LIMIT\s+\d+\s*;?\s*$", "", sql, flags=re.IGNORECASE)

    return sql.strip().rstrip(";")


def execute_section(title: str, sql: str, question: str):
    """Run one planned section, print it as a titled table, and return the dataframe
    (or None on error / empty / blocked) for downstream summarization."""
    safe, kw = is_safe_query(sql or "")
    if not safe:
        print(f"\n### {title}")
        print(f"  SAFETY BLOCK: query contains '{kw}' - not executed.")
        return None

    sql = post_process_sql(sql, question)
    print(f"\n### {title}")
    if DEV_MODE:
        print(f"   SQL: {sql}")

    try:
        df = pd.read_sql(sql, ENGINE)
    except Exception as exc:
        print(f"   ERROR: {exc}")
        return None

    if df.empty:
        print("   (no matching rows)")
        return None

    # Single-row aggregate that came back all NULL (e.g. SUM over zero matching rows) -> no data
    numeric_cols = df.select_dtypes(include="number").columns
    if len(df) == 1 and len(numeric_cols) > 0 and df[numeric_cols].isna().all().all():
        print("   (no matching rows)")
        return None

    # Format numeric columns with thousands separators; suffix EUR on money columns
    money_keywords = ("amount", "revenue", "price", "total")
    non_money_overrides = ("row_count", "count", "month", "year", "id")
    formatted = df.copy()
    for col in formatted.columns:
        col_lower = col.lower()
        is_money = any(k in col_lower for k in money_keywords) and not any(
            k in col_lower for k in non_money_overrides
        )
        if pd.api.types.is_float_dtype(formatted[col]):
            if is_money:
                formatted[col] = formatted[col].map(
                    lambda v: f"{v:,.2f} EUR" if pd.notna(v) else ""
                )
            else:
                formatted[col] = formatted[col].map(
                    lambda v: f"{v:,.2f}" if pd.notna(v) else ""
                )
        elif pd.api.types.is_integer_dtype(formatted[col]):
            # Payer is a numeric ID, NOT a quantity -- show as-is without thousands separator
            if col_lower in ("payer", "payer_id"):
                formatted[col] = formatted[col].map(lambda v: f"{v}" if pd.notna(v) else "")
            elif col_lower in ("is_reefer", "is_oog", "is_full", "is_imo"):
                formatted[col] = formatted[col].map(
                    lambda v: "Yes" if v in (1, True) else ("No" if v in (0, False) else "")
                )
            else:
                formatted[col] = formatted[col].map(lambda v: f"{v:,}" if pd.notna(v) else "")

    # Friendlier display labels (does NOT touch the raw df returned for the summarizer)
    display_renames = {
        "customer_id": "Customer",
        "payer": "Payer ID",
        "payer_id": "Payer ID",
        "competence_month": "Month",
        "competence_year": "Year",
        "main_class": "Main Class",
        "activity_description": "Activity",
        "activity_id": "Activity ID",
        "invoice_line_txt": "Line Text",
        "invoice_line_txt_code": "Line Code",
        "sapcode": "SAP Code",
        "description": "Description",
        "is_reefer": "Reefer",
        "is_oog": "OOG",
        "is_full": "Full",
        "is_imo": "IMO",
        "total_amount": "Total Amount",
        "total_revenue": "Total Revenue",
        "row_count": "Row Count",
    }
    formatted = formatted.rename(columns=display_renames)

    print(formatted.to_string(index=False))
    return df  # return the raw (unformatted) df so the summarizer keeps exact numbers


def render_final_summary(question: str, results: list[tuple[str, "pd.DataFrame"]], print_output: bool = True) -> str | None:
    """Generate a short plain-English summary. Branches on number of sections:
    - 1 section  -> single professional sentence (no lists, no "tables above" line)
    - multiple   -> structured sentence plan ending with "See the tables above..."

    Returns the summary string (None when results is empty). Prints to stdout
    unless print_output=False (used by the API layer).
    """
    if not results:
        return None

    # Build a compact textual digest of every section so the LLM sees the actual numbers
    digest_parts = []
    for title, df in results:
        head = df.head(12)
        digest_parts.append(f"-- {title} --\n{head.to_string(index=False)}")
    digest = "\n\n".join(digest_parts)

    if len(results) == 1:
        title, df = results[0]
        row_count = len(df)
        col_count = len(df.columns)
        shape_hint = (
            "single value" if row_count == 1 and col_count == 1
            else f"{row_count} rows, {col_count} columns"
        )
        syn_prompt = f"""
<system>
You are an Invoice Data Analyst. The user asked a question and a SINGLE table of results was shown to them. Your job is to write a brief, professional plain-English answer that ANSWERS THE QUESTION directly.
</system>

<user_question>
{question}
</user_question>

<result_table title="{title}" shape="{shape_hint}">
{digest}
</result_table>

<strict_rules>
1. LENGTH: ONE sentence, or TWO MAXIMUM if absolutely necessary. No bulleted or numbered lists. EVER.
2. NEVER end with "See the tables above for the full breakdown." -- there is only one table, the user already sees it. Just answer.
3. FACT FIDELITY: only use numbers and labels that appear in <result_table>. Do not invent.
4. CURRENCY: amounts (columns whose name contains 'amount' / 'revenue' / 'total_amount' / 'total_revenue') are EUR. Suffix monetary numbers with " EUR" (e.g. 18,260.23 EUR). Counts / row counts / total_count / total_rows are NOT monetary -- never put EUR on them.
5. NUMBER FORMAT: thousands separator + two decimals for money (18,260.23 EUR); thousands separator only for counts (1,234). NEVER use scientific notation (e.g. 7.847500e+09 is FORBIDDEN). Always write the full digit-grouped number, even for billions (e.g. 7,847,499,645.00 EUR).
6. PAYER LABELING: payer values are IDs (e.g. 300007) -> "Payer ID 300007".
7. CUSTOMER LABELING: customer_id values (e.g. 'HLC') -> "Customer HLC".
8. STYLE: professional, neutral, direct. No filler ("Based on the data..."). No questions back to the user.
9. SHAPE HANDLING:
   - Single value: state the value with its context (e.g. "The total invoice amount for 2026 is 22,479.53 EUR.").
   - Top-N list: name the top 1-2 items with their amounts (e.g. "Payer ID 300007 led with 18,260.23 EUR, followed by Payer ID 300034 at 2,354.86 EUR.").
   - Many rows: state the overall shape and the leader (e.g. "Three main classes contributed, led by 1- Handling at 16,876.55 EUR.").
</strict_rules>
"""
    else:
        syn_prompt = f"""
<system>
You are an Invoice Data Analyst. The user asked a question, and several SQL queries were run. The tables are already on screen. Write a short plain-English summary (3 to 6 sentences) of the main findings, then point the user to the tables.
</system>

<user_question>
{question}
</user_question>

<results>
{digest}
</results>

<strict_rules>
1. FACT FIDELITY: Use ONLY numbers and labels that appear in <results>. Do not invent.
2. CURRENCY: amounts (columns named amount / total_amount / total_revenue / revenue) are EUR. Suffix monetary numbers with " EUR" (e.g. 18,260.23 EUR). Counts (row_count, total_count, total_rows) are NEVER monetary -- no EUR.
3. NUMBER FORMAT: thousands separator + two decimals for money; thousands separator only for counts. NEVER use scientific notation (e.g. 7.847500e+09 is FORBIDDEN). Always write the full digit-grouped number, even for billions (e.g. 7,847,499,645.00 EUR).
4. SENTENCE PLAN (follow this order STRICTLY; emit each sentence ONLY if the matching section exists):
   - Sentence 1 ("Grand Total" section, MANDATORY when present, MUST BE FIRST): "The overall total <for <period> if known> is <grand_total> EUR."
   - Sentence 2 ("By Customer" section): "Customer <top_customer_id> led with <amount> EUR."
   - Sentence 3 ("By Main Class"): name the top main class with its amount.
   - Sentence 4 ("By Activity Description"): name the top activity with its amount.
   - Sentence 5 ("By Month"): name the peak month (as "Month N") with its amount.
   - Sentence 6 (container flags or top payer): one short callout.
   - Final sentence: "See the tables above for the full breakdown."
5. PAYER LABELING: payer values are IDs (e.g. 300007) -> "Payer ID 300007".
6. CUSTOMER LABELING: customer_id values (e.g. 'HLC') -> "Customer HLC".
7. NO LISTS, NO HEADERS, NO MARKDOWN -- plain prose only.
</strict_rules>
"""
    summary = llm.invoke(syn_prompt).strip()
    if print_output:
        print("\n## SUMMARY:")
        print(summary)
        print()
    return summary


def run_invoice_query(question):
    # Scope guard: if nothing in the question maps to an invoice column, decline politely
    # without spending an LLM call on it.
    if not extract_linked_columns(question):
        print(f"## ANSWER: {OFF_TOPIC_REPLY}\n")
        return

    if DEV_MODE:
        print(f"\n## PLANNING queries for: {question}")
    sections = plan_queries(question)
    if not sections:
        if DEV_MODE:
            print("## Planner returned no sections; falling back to single-query path.")
        _run_single_query_fallback(question)
        return

    if DEV_MODE:
        print(f"## Planner produced {len(sections)} section(s): " +
              ", ".join(s["title"] for s in sections))
    results = []
    for section in sections:
        df = execute_section(section["title"], section["sql"], question)
        if df is not None:
            results.append((section["title"], df))
    render_final_summary(question, results)


def _run_single_query_fallback(question):
    """Used if the planner returns nothing: build one SQL via the original prompt
    and route it through execute_section so output formatting stays consistent."""
    prompt = build_prompt(question, parser.get_format_instructions())
    raw = llm.invoke(prompt)
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        print(f"## ANSWER: {OFF_TOPIC_REPLY}\n")
        return
    try:
        data = json.loads(match.group())
        if 'properties' in data:
            data = data['properties']
    except json.JSONDecodeError:
        print(f"## ANSWER: {OFF_TOPIC_REPLY}\n")
        return

    sql = data.get('sql') or data.get('query') or data.get('sql_query')
    if not sql:
        print(f"## ANSWER: {OFF_TOPIC_REPLY}\n")
        return

    df = execute_section("Result", sql, question)
    if df is not None:
        render_final_summary(question, [("Result", df)])


if __name__ == "__main__":
    print("\n=======================================================")
    print("Text-to-SQL Dynamic Workflow Test")
    print("=======================================================\n")
    questions = [
        "What is the total invoice amount for the year 2026?",
        "How many invoice line rows are recorded in total?",
        "What is the total amount for all Full rows?",
        "What are the top 10 payers by total revenue?",
        "What is the total revenue generated by payer '300007'?",

        "Show me the total amount invoiced per main_class.",
        "What is the total amount for each activity_description?",
        "List the total number of rows per payer.",
        "Show me the total revenue per month for the year 2026.",
        "Calculate the total invoice amount grouped by main_class.",

        "What are the top 3 payers by total amount invoiced?",
        "Who are the top 5 customers by row count?",
        "List the 10 highest amounts in the table.",
        "Which 3 activity descriptions generated the least amount of revenue?",
        "Show me the top 2 payers by total amount in month 2 of 2026.",

        "What is the total amount for reefer rows that were also IMO (dangerous)?",
        "How many rows were both OOG (Out of Gauge) and Full?",
        "Show me all invoice lines for payer '300007' in month 3 of 2026.",
        "What is the total invoice amount for dangerous (IMO) rows that are NOT reefers?",
        "How many empty (not Full) reefer rows were handled in 2026?",

        "Which payers have a total invoice amount exceeding 1,000,000?",
        "List all activity descriptions that appear in more than 500 rows.",
        "Which payers generated a total amount between 50,000 and 100,000?",
        "Find all payers who had more than 10 reefer rows in month 1 of 2026.",
        "What is the total revenue for rows where the payer is missing (NULL)?"
    ]

    if RUN_TESTS:
        count = 0
        for q in questions:
            count += 1
            if not q.strip():
                continue
            print(f"## QUESTION {count}: {q}")
            run_invoice_query(q)
    else:
        print("(Test suite skipped -- RUN_TESTS = False)")

    print("\n=======================================================")
    print("Interactive mode -- ask your own questions")
    print("Type 'quit', 'exit', or Ctrl+C to leave.")
    print("=======================================================\n")
    while True:
        try:
            user_q = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break
        if not user_q:
            continue
        if user_q.lower() in {"quit", "exit", "q"}:
            print("Bye.")
            break
        run_invoice_query(user_q)
