"""
Text-to-SQL chatbot loading an Ollama GGUF blob directly via llama-cpp-python.
Same in-process loading pattern as qwen_vl_invoice.py / ChatBot_Script_HF.py,
but reuses the model file Ollama already downloaded -- no Ollama server, no
re-download from Hugging Face, and the GGUF is already quantized (typically
Q4_K_M for qwen2.5:3b).

Default model path points at the user's blob:
    C:\\Users\\Mido\\.ollama\\models\\blobs\\sha256-6a0746a1ec1aef3e7ec53868f220ff6e389f6f8ef87a01d77c96807de94ca2aa
which is qwen2.5:3b. For better SQL accuracy at the same size, consider:
    ollama pull qwen2.5-coder:3b
then point --model at the new ~4 GB blob (find it via `ollama show qwen2.5-coder:3b --modelfile`).
"""

import argparse
import ast
import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field
from llama_cpp import Llama
from langchain_community.utilities import SQLDatabase
from langchain_core.output_parsers import JsonOutputParser


DEFAULT_MODEL_PATH = r"C:\Users\Mido\.ollama\models\blobs\sha256-6a0746a1ec1aef3e7ec53868f220ff6e389f6f8ef87a01d77c96807de94ca2aa"
CONNECTION_STRING = (
    "postgresql+psycopg2://root:Initial123@10.20.33.110:9069/ai_db"
)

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
        "question": "Show me all invoice lines for payer 'ACME' in month 3 of 2026.",
        "sql": "SELECT payer, competence_month, competence_year, amount FROM vessel_invoice_lines WHERE payer = 'ACME' AND competence_year = 2026 AND competence_month = 3 LIMIT 15"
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

    "payer": "payer (VARCHAR) - The paying client entity name.",
    "customer": "customer_id (VARCHAR) - Unique account identifier for clients.",
    "sap": "sapcode (VARCHAR) - SAP financial accounting code.",
    "sapcode": "sapcode (VARCHAR) - SAP financial accounting code.",
    "class": "main_class (VARCHAR) - High-level invoice category derived from sapcode (e.g. '1- Handling', '2- Accessories', '3- Ancillaries', '4- Other Operational Revenues', '5- Commissions & Rebates').",
    "main class": "main_class (VARCHAR) - High-level invoice category derived from sapcode.",
    "description": "description (VARCHAR) - Detailed sub-category derived from sapcode (e.g. 'Transshipment', 'Local', 'Full storage', 'Empty storage', 'Surcharges', 'Reefer connection').",
}


def links_schema(user_question: str) -> str:
    linked = set()
    question_lower = user_question.lower()
    for key, description in SCHEMA_MAP.items():
        if key in question_lower:
            linked.add(description)

    if re.search(r"\b(20\d{2})\b", question_lower):
        linked.add(SCHEMA_MAP["year"])

    if re.search(r"\b(0?[1-9]|1[0-2])\b", question_lower) or "month" in question_lower:
        linked.add(SCHEMA_MAP["month"])

    print(f"## Debug: Extracted linked columns for schema: {linked}")

    return "TABLE: vessel_invoice_lines\nVALID AVAILABLE COLUMNS:\n" + \
           "".join(f"- {col}\n" for col in linked)


def build_prompt(question: str, format_instructions: str) -> str:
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
8. LIST ALL LIMITS: If the question asks to "list all" or "show all", LIMIT the output to a maximum of 15 rows.
9. TABLE: The ONLY table is vessel_invoice_lines. Do not reference any other table. Do not use brackets [] around identifiers.
</strict_rules>

<examples>
{dynamic_examples}
</examples>

{format_instructions}

<user_question>
{question}
</user_question>
"""


# --------------------------------------------------------------------------
# Local LLM wrapper -- GGUF via llama-cpp-python
# --------------------------------------------------------------------------

@lru_cache(maxsize=2)
def load_llama(model_path: str, n_ctx: int, n_gpu_layers: int) -> Llama:
    if not Path(model_path).exists():
        raise FileNotFoundError(
            f"GGUF blob not found: {model_path}\n"
            "Pull the model with `ollama pull qwen2.5:3b` (or pass --model PATH)."
        )
    return Llama(
        model_path=model_path,
        n_ctx=n_ctx,
        n_gpu_layers=n_gpu_layers,
        chat_format="qwen",
        verbose=False,
    )


class LocalLLM:
    """Drop-in replacement for OllamaLLM. .invoke(prompt) -> str."""

    def __init__(
        self,
        model_path: str = DEFAULT_MODEL_PATH,
        n_ctx: int = 4096,
        n_gpu_layers: int = 0,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ):
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_gpu_layers = n_gpu_layers
        self.max_tokens = max_tokens
        self.temperature = temperature

    def invoke(self, prompt: str) -> str:
        llm = load_llama(self.model_path, self.n_ctx, self.n_gpu_layers)
        response = llm.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        return response["choices"][0]["message"]["content"]


# --------------------------------------------------------------------------
# Query runner -- same two-pass flow as ChatBot_Script_v2.py
# --------------------------------------------------------------------------

def run_invoice_query(question: str, llm: LocalLLM, db: SQLDatabase) -> None:
    prompt = build_prompt(question, parser.get_format_instructions())
    raw = llm.invoke(prompt)

    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        print("## Error: Model failed to return structural JSON.")
        return

    try:
        data = json.loads(match.group())
        if 'properties' in data:
            data = data['properties']
    except json.JSONDecodeError:
        print("## Error: Extracted string was not valid JSON.")
        return

    sql = data.get('sql')
    safe, kw = is_safe_query(sql or "")
    if not safe:
        print(f"SAFETY BLOCK: query contains '{kw}' - not executed.")
        return

    if not sql:
        print(f"## Warning: Model omitted the 'sql' key. Full response was: {data}")
        sql = data.get('query') or data.get('sql_query')
        if not sql:
            print("## Error: Could not extract any SQL query string from the model output.")
            return

    # Convert SELECT TOP N (T-SQL) to LIMIT N (PostgreSQL) if the model slips
    top_match = re.search(r"SELECT\s+TOP\s+(\d+)\s+", sql, re.IGNORECASE)
    if top_match:
        n = top_match.group(1)
        sql = re.sub(r"SELECT\s+TOP\s+\d+\s+", "SELECT ", sql, count=1, flags=re.IGNORECASE)
        if "LIMIT" not in sql.upper():
            sql = sql.rstrip().rstrip(";") + f" LIMIT {n}"

    # Strip any leftover bracketed identifiers like [column] -> column
    sql = re.sub(r"\[([A-Za-z0-9_]+)\]", r"\1", sql)

    print(f"\n## GENERATED SQL: {sql}")

    actual_data = None
    attempts = 3

    for i in range(attempts):
        try:
            raw_result = db.run(sql)
            if isinstance(raw_result, str):
                try:
                    actual_data = ast.literal_eval(raw_result)
                except Exception:
                    actual_data = [raw_result]
            else:
                actual_data = raw_result
            break
        except Exception as db_error:
            print(f"## SQL Execution Attempt {i+1} Failed. Refining...")
            if i == attempts - 1:
                print(f"## Execution failure threshold reached: {db_error}")
                return

            correction_prompt = f"""
            The PostgreSQL query you generated failed with this database error: {str(db_error)}
            Original Question: {question}
            Bad SQL: {sql}

            Fix the query syntax errors. Respond ONLY with a valid JSON object containing the 'sql' key.
            """
            raw = llm.invoke(correction_prompt)
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                try:
                    fix_data = json.loads(match.group())
                    if 'properties' in fix_data:
                        fix_data = fix_data['properties']
                    sql = fix_data.get('sql') or fix_data.get('query')
                    if not sql:
                        print("## Refinement failed to provide a valid SQL query key.")
                        return
                except Exception as parse_err:
                    print(f"## Refinement JSON parse error: {parse_err}")
                    return

    row_count = len(actual_data) if isinstance(actual_data, list) else 1
    print(f"## DATABASE RESULT ({row_count} rows found): {actual_data}")

    clean_data_str = ""
    is_scalar = False

    if (isinstance(actual_data, list) and len(actual_data) == 1
            and isinstance(actual_data[0], tuple) and len(actual_data[0]) == 1):
        val = actual_data[0][0]
        is_scalar = True
        if isinstance(val, (int, float)):
            clean_data_str = f"{val:,.2f}" if isinstance(val, float) else f"{val:,}"
        else:
            clean_data_str = str(val)
    else:
        clean_data_str = str(actual_data)

    if is_scalar:
        data_type_hint = (
            f"The database returned a single calculated grand total/count numerical value: "
            f"{clean_data_str}. Your job is simply to state this value directly."
        )
    else:
        data_type_hint = (
            f"The database returned a list containing exactly {row_count} specific rows/items. "
            f"Your job is to list or summarize these specific records. "
            f"Do not say it is a count or say there are no items."
        )

    syn_prompt = f"""
<system>
You are an Invoice Data Analyst translator. Your job is to convert raw database outputs into a single, direct plain English sentence for the business user.
</system>

<context>
USER QUESTION: {question}
DATA TYPE TYPE HINT: {data_type_hint}
PRE-FORMATTED RAW DATA FROM DATABASE: {clean_data_str}
</context>

<strict_rules>
1. NO GUESSED METRICS: Do not invent numbers, totals, or counts that are missing from the data.
2. VALUE FIDELITY: Use the text sequence '{clean_data_str}' directly in your answer. Do not truncate, change decimals, or drop digits.
3. LIST RECOGNITION: If data contains multiple items, you must mention those items. Never say 'There are no items found' if rows found is greater than 0.
4. DIRECTNESS: Do not write introductory fluff like "Based on the data provided...". Answer the question directly in one concise sentence.
</strict_rules>
"""

    print(f"## ANSWER: {llm.invoke(syn_prompt)}\n")


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main() -> None:
    arg_parser = argparse.ArgumentParser(description="Text-to-SQL chatbot loading an Ollama GGUF blob directly.")
    arg_parser.add_argument("--model", default=DEFAULT_MODEL_PATH, help="Path to the GGUF blob file (sha256-... in .ollama/models/blobs).")
    arg_parser.add_argument("--n-ctx", type=int, default=4096, help="Context window size.")
    arg_parser.add_argument("--n-gpu-layers", type=int, default=0, help="Layers to offload to GPU. 0 = CPU only, -1 = all layers (requires CUDA build of llama-cpp-python).")
    arg_parser.add_argument("--question", help="A single question. If omitted, runs the built-in test suite.")
    args = arg_parser.parse_args()

    print("### Connecting to PostgreSQL and loading model from GGUF blob...")
    print(f"### Model path: {args.model}")
    db = SQLDatabase.from_uri(CONNECTION_STRING)
    llm = LocalLLM(model_path=args.model, n_ctx=args.n_ctx, n_gpu_layers=args.n_gpu_layers)

    if args.question:
        print(f"\n## QUESTION: {args.question}")
        run_invoice_query(args.question, llm, db)
        return

    questions = [
        "What is the total invoice amount for the year 2026?",
        "How many invoice line rows are recorded in total?",
        "What is the total amount for all Full rows?",
        "What are the top 10 payers by total revenue?",
        "What is the total revenue generated by payer 'ACME'?",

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
        "Show me all invoice lines for payer 'ACME' in month 3 of 2026.",
        "What is the total invoice amount for dangerous (IMO) rows that are NOT reefers?",
        "How many empty (not Full) reefer rows were handled in 2026?",

        "Which payers have a total invoice amount exceeding 1,000,000?",
        "List all activity descriptions that appear in more than 500 rows.",
        "Which payers generated a total amount between 50,000 and 100,000?",
        "Find all payers who had more than 10 reefer rows in month 1 of 2026.",
        "What is the total revenue for rows where the payer is missing (NULL)?",
    ]

    print("\n=======================================================")
    print("Text-to-SQL Dynamic Workflow Test (GGUF direct)")
    print("=======================================================\n")

    for count, q in enumerate(questions, 1):
        if not q.strip():
            continue
        print(f"## QUESTION {count}: {q}")
        run_invoice_query(q, llm, db)


if __name__ == "__main__":
    main()
