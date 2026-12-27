"""REST API around ChatBot_Script_v2 -- POST a question, get tables + summary.

Install:
    pip install fastapi uvicorn

Run:
    python api.py
    # or: uvicorn api:app --host 0.0.0.0 --port 8010

Endpoints:
    POST /ask         { "question": "give me a resume of 2026" }
    GET  /health      basic liveness check
    GET  /docs        auto-generated Swagger UI (FastAPI)

Importing ChatBot_Script_v2 triggers Excel load + Ollama connect ONCE at startup
(the script's side effects). Subsequent /ask calls reuse the warm engine + model.
"""

from __future__ import annotations

import time
from typing import Any

import pandas as pd
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import ChatBot_Script_v2 as bot  # triggers Excel load + Ollama connect at import time


app = FastAPI(
    title="TextToSQL Invoice API",
    description="POST a natural-language question about invoice revenue data.",
    version="1.0.0",
)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, description="Natural-language question.")


class TableData(BaseModel):
    sql: str | None = None
    columns: list[str] | None = None
    rows: list[dict[str, Any]] | None = None
    error: str | None = None


class AskResponse(BaseModel):
    question: str
    off_topic: bool
    reply: str | None = None                  # populated when off_topic=True
    tables: dict[str, TableData] = {}         # keyed by section title
    summary: str | None = None                # final plain-English summary
    elapsed_ms: int


def _df_to_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convert a DataFrame to JSON-safe records (NaN -> None, bools/numerics preserved)."""
    cleaned = df.where(pd.notna(df), None)
    return cleaned.to_dict(orient="records")


def _is_aggregate_no_data(df: pd.DataFrame) -> bool:
    """Mirror the no-data heuristic used by execute_section."""
    if df.empty:
        return True
    numeric_cols = df.select_dtypes(include="number").columns
    if len(df) == 1 and len(numeric_cols) > 0 and df[numeric_cols].isna().all().all():
        return True
    return False


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": bot.MODEL_NAME, "table": bot.EXCEL_TABLE_NAME}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    start = time.time()
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Empty question.")

    # 1. Scope guard -- off-topic short-circuit, no LLM call
    if not bot.extract_linked_columns(question):
        return AskResponse(
            question=question,
            off_topic=True,
            reply=bot.OFF_TOPIC_REPLY,
            tables={},
            summary=None,
            elapsed_ms=int((time.time() - start) * 1000),
        )

    # 2. Plan
    planned = bot.plan_queries(question)
    if not planned:
        return AskResponse(
            question=question,
            off_topic=False,
            tables={},
            summary="The planner could not produce any SQL for this question.",
            elapsed_ms=int((time.time() - start) * 1000),
        )

    # 3. Execute each section
    tables: dict[str, TableData] = {}
    results: list[tuple[str, pd.DataFrame]] = []

    def _unique_key(title: str) -> str:
        """Avoid collisions if the planner ever emits two sections with the same title."""
        if title not in tables:
            return title
        i = 2
        while f"{title} ({i})" in tables:
            i += 1
        return f"{title} ({i})"

    for plan_section in planned:
        title = plan_section.get("title", "Result")
        raw_sql = plan_section.get("sql", "")
        key = _unique_key(title)

        safe, kw = bot.is_safe_query(raw_sql or "")
        if not safe:
            tables[key] = TableData(error=f"blocked: contains '{kw}'")
            continue

        sql = bot.post_process_sql(raw_sql, question)
        try:
            df = pd.read_sql(sql, bot.ENGINE)
        except Exception as exc:
            tables[key] = TableData(sql=sql, error=str(exc))
            continue

        if _is_aggregate_no_data(df):
            tables[key] = TableData(sql=sql, columns=list(df.columns), rows=[])
            continue

        tables[key] = TableData(
            sql=sql,
            columns=list(df.columns),
            rows=_df_to_records(df),
        )
        results.append((title, df))

    # 4. Summary (LLM call) -- uses the same prompt logic as the CLI
    summary = bot.render_final_summary(question, results, print_output=False)

    return AskResponse(
        question=question,
        off_topic=False,
        tables=tables,
        summary=summary,
        elapsed_ms=int((time.time() - start) * 1000),
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8010, log_level="info")
